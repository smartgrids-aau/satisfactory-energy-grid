// DataGetters.cpp
#include "DataGetters.h"
#include "Buildables/FGBuildableFactory.h"
#include "Containers/Array.h"
#include "Containers/UnrealString.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "FGBuildableSubsystem.h"
#include "FGCircuitSubsystem.h"
#include "FGPowerInfoComponent.h"
#include "HAL/Platform.h"
#include "Templates/SharedPointer.h"
#include "cmath"

DEFINE_LOG_CATEGORY(LogDataGetters);

/**
Returns all power Circuits in the world

Returns an empty JSON String if no power circuits were found

@return a JSON object with the circuits
*/
TSharedPtr<FJsonObject> DataGetter::getPower() {
  TSharedPtr<FJsonObject> outJson{MakeShareable(new FJsonObject())};
  UWorld *gameWorld = GetGameWorld();
  TArray<TSharedPtr<FJsonValue>> Circuits;

  AFGCircuitSubsystem *CircuitSubSystem =
      AFGCircuitSubsystem::Get(gameWorld);

  if (!CircuitSubSystem) {
    outJson->SetArrayField(TEXT("Circuits"), Circuits);
    return outJson;
  }

  for (UFGCircuitGroup *CircuitGroup : CircuitSubSystem->mCircuitGroups) {
    UFGPowerCircuitGroup *PowerGroup = Cast<UFGPowerCircuitGroup>(CircuitGroup);
    
    if (PowerGroup->mCircuits.Num() == 0) continue;
    UFGPowerCircuit *PowerCircuit = PowerGroup->mCircuits[0];
    UFGCircuit *Circuit = Cast<UFGCircuit>(PowerCircuit);

    TSharedPtr<FJsonObject> JCircuit = MakeShared<FJsonObject>();

    int32 CircuitID = Circuit->GetCircuitGroupID();

    TArray<TSharedPtr<FJsonValue>> JCircuits;
    for (UFGPowerCircuit *PCircuit : PowerGroup->mCircuits) {
      JCircuits.Add(MakeShared<FJsonValueNumber>(PCircuit->GetCircuitID()));
    }

    JCircuit->Values.Add("CircuitGroupID", MakeShared<FJsonValueNumber>(CircuitID));
    JCircuit->Values.Add("PowerProduction", MakeShared<FJsonValueNumber>(PowerGroup->mBaseProduction));
    JCircuit->Values.Add("PowerConsumed", MakeShared<FJsonValueNumber>(PowerGroup->mConsumption));
    JCircuit->Values.Add("PowerCapacity", MakeShared<FJsonValueNumber>(PowerGroup->mMaximumProductionCapacity));
    JCircuit->Values.Add("PowerMaxConsumed", MakeShared<FJsonValueNumber>(PowerGroup->mMaximumPowerConsumption));
    JCircuit->Values.Add("AssociatedCircuits", MakeShared<FJsonValueArray>(JCircuits));

    Circuits.Add(MakeShared<FJsonValueObject>(JCircuit));
  };

  outJson->SetArrayField(TEXT("Circuits"), Circuits);
  return outJson;
}

/**
Get the Power Consumption of a single Factory

@param Factory The factory from which the power should be aquired

@return Returns a JSON object with the power info
*/
TSharedPtr<FJsonObject>
DataGetter::getPowerConsumptionJSON(AFGBuildableFactory *Factory) {
  UFGPowerInfoComponent *PowerInfo = Factory->GetPowerInfo();
  TSharedPtr<FJsonObject> JCircuit = MakeShared<FJsonObject>();
  int32 CircuitGroupID = -1;
  int32 CircuitID = -1;
  float PowerConsumed = -1;
  float MaxPowerConsumed = -1;
  float BasePowerConsumption = Factory->GetDefaultProducingPowerConsumption();
  float TargetConsumptionCalc = -1;

  if (IsValid(PowerInfo)) {
    static constexpr float AlienOverclockExponent = 1.321928f;
    UFGPowerCircuit *PowerCircuit = PowerInfo->GetPowerCircuit();
    if (IsValid(PowerCircuit)) {
      CircuitGroupID = PowerCircuit->GetCircuitGroupID();
      CircuitID = PowerCircuit->GetCircuitID();
      PowerConsumed = PowerInfo->GetActualConsumption();
      MaxPowerConsumed = PowerInfo->GetMaximumTargetConsumption();
      TargetConsumptionCalc = MaxPowerConsumed /
                              pow(Factory->GetCurrentProductionBoost(), 2) /
                              pow(Factory->GetCurrentPotential(), AlienOverclockExponent);
    }
  }

  JCircuit->Values.Add("CircuitGroupID", MakeShared<FJsonValueNumber>(CircuitGroupID));
  JCircuit->Values.Add("CircuitID", MakeShared<FJsonValueNumber>(CircuitID));
  JCircuit->Values.Add("PowerConsumed", MakeShared<FJsonValueNumber>(PowerConsumed));
  JCircuit->Values.Add("MaxPowerConsumed", MakeShared<FJsonValueNumber>(MaxPowerConsumed));
  JCircuit->Values.Add("BasePowerConsumed", MakeShared<FJsonValueNumber>(BasePowerConsumption));
  JCircuit->Values.Add("BaseProductionCalc", MakeShared<FJsonValueNumber>(TargetConsumptionCalc));

  return JCircuit;
};

/**
Get Overclock parametrics from a factory

@return a JSON Object with the Overclock info
*/
TSharedPtr<FJsonObject>
DataGetter::getOverclockJson(AFGBuildableFactory *Factory) {
  TSharedPtr<FJsonObject> outJSON = MakeShared<FJsonObject>();
  bool isOverclocked = Factory->IsOverclocked();
  float currentPotential = Factory->GetCurrentPotential();

  outJSON->Values.Add("IsOverclocked", MakeShared<FJsonValueBoolean>(isOverclocked));
  outJSON->Values.Add("CurrentOverclock", MakeShared<FJsonValueNumber>(currentPotential));
  return outJSON;
};

/**
Get alien overclock parametrics from a factory

@return a JSON object with the alien overclock info
*/
TSharedPtr<FJsonObject>
DataGetter::getProductionBoost(AFGBuildableFactory *Factory) {
  TSharedPtr<FJsonObject> outJSON = MakeShared<FJsonObject>();
  bool isAlienOverclocked = Factory->IsAlienOverclocked();
  float currentPotential = Factory->GetCurrentProductionBoost();

  outJSON->Values.Add("IsAlienOverclock", MakeShared<FJsonValueBoolean>(isAlienOverclocked));
  outJSON->Values.Add("CurrentProductionBoost", MakeShared<FJsonValueNumber>(currentPotential));
  return outJSON;
};

/**
Function to get Building info from game

@return a JSON object with all buildings
*/
TSharedPtr<FJsonObject> DataGetter::getBuildings() {
  TSharedPtr<FJsonObject> OutJson = MakeShareable(new FJsonObject());
  
  TArray<TSharedPtr<FJsonValue>> Buildings;
  
  AFGBuildableSubsystem *BuildableSubsystem = AFGBuildableSubsystem::Get(GetGameWorld());
  
  if (!BuildableSubsystem) return OutJson;

  TArray<AFGBuildableFactory *> BuildableFactories;

  BuildableSubsystem->GetTypedBuildable<AFGBuildableFactory>(BuildableFactories);

  if (BuildableFactories.Num() == 0) return OutJson;

  for (AFGBuildableFactory *BuildableFactory : BuildableFactories) {
    TSharedPtr<FJsonObject> JUsage = MakeShared<FJsonObject>();

    JUsage->Values.Add("Name", MakeShared<FJsonValueString>(BuildableFactory->mDisplayName.ToString()));
    JUsage->Values.Add("ObjectIDSession", MakeShared<FJsonValueString>(BuildableFactory->GetName()));
    JUsage->Values.Add("HasPower", MakeShared<FJsonValueBoolean>(BuildableFactory->HasPower()));
    JUsage->Values.Add("PowerInfo", MakeShared<FJsonValueObject>(getPowerConsumptionJSON(BuildableFactory)));
    JUsage->Values.Add("Overclock", MakeShared<FJsonValueObject>(getOverclockJson(BuildableFactory)));
    JUsage->Values.Add("AlienOverclock", MakeShared<FJsonValueObject>(getProductionBoost(BuildableFactory)));

    Buildings.Add(MakeShared<FJsonValueObject>(JUsage));
  }
  OutJson->SetArrayField(TEXT("Buildings"), Buildings);
  return OutJson;
}

TSharedPtr<FJsonObject> DataGetter::getBoth() {
  TSharedPtr<FJsonObject> outJSON = getBuildings();
  outJSON->SetArrayField(TEXT("Circuits"), getPower()->GetArrayField(TEXT("Circuits")));
  return outJSON;
}

/**
Function to get the game World

@return pointer to the current Game World
*/
UWorld *DataGetter::GetGameWorld() {
  // Try to get the world from the game viewport
  if (GEngine && GEngine->GameViewport) {
    return GEngine->GameViewport->GetWorld();
  }
  // Alternative: Try to get the first world from the engine
  if (GEngine) {
    const TIndirectArray<FWorldContext> &WorldContexts =
        GEngine->GetWorldContexts();
    for (const FWorldContext &Context : WorldContexts) {
      if (Context.WorldType == EWorldType::Game) {
        return Context.World();
      }
    }
  }

  return nullptr;
}