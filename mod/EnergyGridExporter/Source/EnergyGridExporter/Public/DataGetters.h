// ConstLogger.h
#pragma once

#include "Buildables/FGBuildableFactory.h"
#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "FGPowerInfoComponent.h"
#include "Templates/SharedPointer.h"
DECLARE_LOG_CATEGORY_EXTERN(LogDataGetters, Verbose, All);

class ENERGYGRIDEXPORTER_API DataGetter {
public:
  DataGetter();
  virtual ~DataGetter() = default;
  static TSharedPtr<FJsonObject> getPower();
  static TSharedPtr<FJsonObject> getBuildings();
  static TSharedPtr<FJsonObject> getBoth();

private:
  static UWorld *GetGameWorld();
  static TSharedPtr<FJsonObject>
  getPowerConsumptionJSON(AFGBuildableFactory *Factory);
  static TSharedPtr<FJsonObject>
  getOverclockJson(AFGBuildableFactory *PowerInfo);
  static TSharedPtr<FJsonObject>
  getProductionBoost(AFGBuildableFactory *Factory);
};