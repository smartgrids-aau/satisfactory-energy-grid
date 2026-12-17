// Copyright Epic Games, Inc. All Rights Reserved.

#pragma once

#include "DataGetters.h"
#include "Dom/JsonObject.h"
#include "Modules/ModuleInterface.h"
#include "Templates/SharedPointer.h"
#include "Templates/UniquePtr.h"
#include "httplib.h"

DECLARE_LOG_CATEGORY_EXTERN(LogEnergyGridExporter, Verbose, All);

class FEnergyGridExporterModule : public IModuleInterface {
public:
  /** IModuleInterface implementation */
  virtual void StartupModule() override;
  virtual void ShutdownModule() override;

private:
  constexpr static int serverPort = 12345;
  FString getJSONFromGameThread(TSharedPtr<FJsonObject> (*function)());

  void attachSimpleJSONResponse(FString URL,
                                TSharedPtr<FJsonObject> (*function)());
  void setupServerResponses();
  void startServer();
  void setupWebSocket();
  httplib::Server server;
  std::atomic_bool shutdownServer {false};
};
