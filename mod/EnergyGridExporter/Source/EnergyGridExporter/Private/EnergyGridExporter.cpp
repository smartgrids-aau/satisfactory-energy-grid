// Copyright Epic Games, Inc. All Rights Reserved.

#include "EnergyGridExporter.h"
#include "Async/Async.h"
#include "Async/Future.h"
#include "Async/TaskGraphInterfaces.h"
#include "Containers/StringConv.h"
#include "Containers/UnrealString.h"
#include "CoreGlobals.h"
#include "DataGetters.h"
#include "Dom/JsonObject.h"
#include "HAL/Platform.h"
#include "Logging/LogVerbosity.h"
#include "Misc/DateTime.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "Templates/SharedPointer.h"
#include <atomic>
#include <chrono>
#include <string>
#include <thread>

#define LOCTEXT_NAMESPACE "FEnergyGridExporterModule"

DEFINE_LOG_CATEGORY(LogEnergyGridExporter);

/**
Startup Module

Starts the Webserver on Module Load

*/
void FEnergyGridExporterModule::StartupModule() {
  // stop execution when cooking the mod
  // else, the cooking process would start the server
  if (IsRunningCommandlet())
    return;
  // start the webserver
  AsyncTask(ENamedThreads::AnyBackgroundThreadNormalTask,
            [this]() { startServer(); });
}

/**
Attach to gamethread and get a JSON

A function which attaches to the GameThread, then
executes another function, which returns a JSON
and then returns that

@param function The function which should be executed in the gamethread

@return a string with the JSON as content
*/
FString FEnergyGridExporterModule::getJSONFromGameThread(
    TSharedPtr<FJsonObject> (*function)()) {
  TPromise<FString> Promise;
  TFuture<FString> Future = Promise.GetFuture();

  // attach to game thread in order to get game data
  AsyncTask(ENamedThreads::GameThread, [&Promise, function]() {
    TSharedPtr<FJsonObject> jsonObject = function();

    if (!jsonObject) {
      Promise.SetValue("{}");
      return;
    }

    // Add a timestamp
    jsonObject->SetNumberField(TEXT("timestamp"),
                               FDateTime::UtcNow().ToUnixTimestampDecimal());

    // write the JSON to a string
    FString tmpString;
    TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&tmpString);

    FJsonSerializer::Serialize(jsonObject.ToSharedRef(), Writer);
    Promise.SetValue(tmpString);
  });

  FString Result = Future.Get();

  return Result;
}

/**
attach a JSON response to a url

This function uses an url and a function to
return a JSON response to a web request.

@param URL the url to attach the response to
@param *function a function which returns the JSON
*/
void FEnergyGridExporterModule::attachSimpleJSONResponse(
    FString URL, TSharedPtr<FJsonObject> (*function)()) {
  server.Get(TCHAR_TO_UTF8(*URL), [this, function](const httplib::Request &,
                                                   httplib::Response &res) {
    FString Result = getJSONFromGameThread(function);
    // send response
    res.set_content(TCHAR_TO_UTF8(*Result), "application/json");
  });
}

/**
Function to set up the websocket

This function sets up the websocket on /ws/both
from which an external program can get both power
consumption as well as all current energy grids
*/
void FEnergyGridExporterModule::setupWebSocket() {
  // create websocket on /ws/both to get power consumption and buildings
  server.WebSocket(
      "/ws/both", [this](const httplib::Request &, httplib::ws::WebSocket &ws) {
        UE_LOG(LogEnergyGridExporter, Log, TEXT("new Websocket"));

        while (!shutdownServer) {
          FString Result = getJSONFromGameThread(DataGetter::getBoth);

          // send the response
          if (!ws.send(TCHAR_TO_UTF8(*Result))) {
            UE_LOG(LogEnergyGridExporter, Log, TEXT("Client Disconnect"));
            break;
          }

          // wait for next second
          auto currentTime = std::chrono::steady_clock::now();
          auto waitUntil =
              std::chrono::time_point_cast<std::chrono::seconds>(currentTime) +
              std::chrono::seconds(1);
          std::this_thread::sleep_until(waitUntil);
        }
      });
}

/** Sets up HTTP endpoints*/
void FEnergyGridExporterModule::setupServerResponses() {
  server.Get("/", [](const httplib::Request &, httplib::Response &res) {
    res.set_content("Hello, World!", "text/plain");
  });

  attachSimpleJSONResponse("/power", DataGetter::getPower);
  attachSimpleJSONResponse("/buildings", DataGetter::getBuildings);
  attachSimpleJSONResponse("/both", DataGetter::getBoth);
  setupWebSocket();
}

/**
Function to initialise the webserver
*/
void FEnergyGridExporterModule::startServer() {
  // return if currently cooking
  if (IsRunningCommandlet())
    return;

  setupServerResponses();

  UE_LOG(LogEnergyGridExporter, Log, TEXT("Server opened on Port %d"),
         serverPort);
  // start the server
  if (!server.listen("0.0.0.0", serverPort)) {
    UE_LOG(LogEnergyGridExporter, Error,
           TEXT("Failed to start server on port %d"), serverPort);
  }
}

/**
Shutdown Module

Executes on module end. Stops the server and all websocket connections
*/
void FEnergyGridExporterModule::ShutdownModule() {
  shutdownServer = true;
  server.stop();
}

#undef LOCTEXT_NAMESPACE

IMPLEMENT_MODULE(FEnergyGridExporterModule, EnergyGridExporter)