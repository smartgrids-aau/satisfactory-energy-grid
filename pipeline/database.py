"""Writes one message of the mod into the SQLite database."""
from sqlalchemy import create_engine, engine
from sqlalchemy.orm import sessionmaker
from models import *
import time, math

rememberedTypes = {}
rememberedRecipes = {}
rememberedBuildings = {}


def writeCircuits(circuits, timestamp):
    newMeasurements = []
    for circuit in circuits:
        new_measurement = PowerMeasurement(
            timestamp=timestamp,
            circuit_id=circuit["AssociatedCircuits"][0],
            circuit_group_id=circuit["CircuitGroupID"],
            power_consumption=circuit["PowerConsumed"],
            max_power_consumption=circuit["PowerMaxConsumed"],
        )
        newMeasurements.append(new_measurement)
    session.bulk_save_objects(newMeasurements)


def writeTypes(buildings):
    global rememberedTypes
    requiredTypes = set([t["Name"] for t in buildings])

    if len(requiredTypes.difference(set(rememberedTypes))) == 0:
        return rememberedTypes

    missingTypes = requiredTypes.difference(
        set(t[0] for t in (session.query(Types.name).all()))
    )

    types = [Types(name=n) for n in missingTypes]
    session.bulk_save_objects(types)
    session.flush()

    newTypes = {t.name: t.id for t in session.query(Types).all()}
    rememberedTypes = newTypes

    return rememberedTypes


def writeRecipes(buildings, types):
    global rememberedRecipes

    basePowerProduction = set([t["PowerInfo"]["BaseProductionCalc"] for t in buildings])
    requiredRecipes = [
        tuple([t["PowerInfo"]["BaseProductionCalc"], types[t["Name"]]])
        for t in buildings
    ]

    if len(set(requiredRecipes).difference(set(rememberedRecipes.keys()))) == 0:
        return rememberedRecipes

    existingRecipes = (
        session.query(Recipes.base_power_consumption, Recipes.building_type)
        .where(Recipes.base_power_consumption.in_(basePowerProduction))
        .where(Recipes.building_type.in_(set(t for t in types.values())))
        .all()
    )

    missingRecipes = set(requiredRecipes).difference(
        set(tuple(i) for i in existingRecipes)
    )

    recipesNew = (
        Recipes(building_type=t[1], base_power_consumption=t[0]) for t in missingRecipes
    )
    session.bulk_save_objects(recipesNew)
    session.flush()

    newRecipes = {
        tuple([t[1], t[2]]): t[0]
        for t in session.query(
            Recipes.id, Recipes.base_power_consumption, Recipes.building_type
        ).all()
    }

    rememberedRecipes = newRecipes

    return rememberedRecipes


def writeBuildingsAll(buildings, types, recipes):
    global rememberedBuildings

    requiredTypes = set(t for t in types.values())
    requiredRecipes = set(t for t in recipes.values())
    requiredOverclocks = set(
        round(t["Overclock"]["CurrentOverclock"], 3) for t in buildings
    )
    requiredAlienOverclocks = set(
        round(t["AlienOverclock"]["CurrentProductionBoost"], 3) for t in buildings
    )
    requiredSessionIDs = set(t["ObjectIDSession"] for t in buildings)

    requiredBuildings = set(
        tuple(
            [
                recipes[
                    tuple([t["PowerInfo"]["BaseProductionCalc"], types[t["Name"]]])
                ],
                types[t["Name"]],
                t["Overclock"]["CurrentOverclock"],
                t["AlienOverclock"]["CurrentProductionBoost"],
                t["ObjectIDSession"],
            ]
        )
        for t in buildings
    )

    if len(requiredBuildings.difference(rememberedBuildings)) == 0:
        return rememberedBuildings

    existingBuildings = (
        session.query(
            Buildings.recipe,
            Buildings.building_type,
            Buildings.overclock,
            Buildings.production_multiplier,
            Buildings.ingame_session_id,
        )
        .where(Buildings.recipe.in_(requiredRecipes))
        .where(Buildings.building_type.in_(requiredTypes))
        .where(Buildings.overclock.in_(requiredOverclocks))
        .where(Buildings.production_multiplier.in_(requiredAlienOverclocks))
        .where(Buildings.ingame_session_id.in_(requiredSessionIDs))
        .all()
    )

    missingBuildings = requiredBuildings.difference(
        set(tuple(i) for i in existingBuildings)
    )

    buildingsNew = (
        Buildings(
            recipe=t[0],
            building_type=t[1],
            overclock=t[2],
            production_multiplier=t[3],
            ingame_session_id=t[4],
        )
        for t in missingBuildings
    )
    session.bulk_save_objects(buildingsNew)
    session.flush()

    newBuildings = {
        tuple([t[1], t[2], t[3], t[4], t[5]]): t[0]
        for t in session.query(
            Buildings.id,
            Buildings.recipe,
            Buildings.building_type,
            Buildings.overclock,
            Buildings.production_multiplier,
            Buildings.ingame_session_id,
        ).all()
    }

    rememberedBuildings = newBuildings

    return rememberedBuildings


def writeMeasurements(buildings, types, recipes, buildingObjects, timestamp):
    measurements = (
        BuildingMeasurements(
            timestamp=timestamp,
            power_consumption=t["PowerInfo"]["PowerConsumed"],
            building=buildingObjects[
                tuple(
                    [
                        recipes[
                            tuple(
                                [t["PowerInfo"]["BaseProductionCalc"], types[t["Name"]]]
                            )
                        ],
                        types[t["Name"]],
                        t["Overclock"]["CurrentOverclock"],
                        t["AlienOverclock"]["CurrentProductionBoost"],
                        t["ObjectIDSession"],
                    ]
                )
            ],
        )
        for t in buildings
    )
    session.bulk_save_objects(measurements)
    session.flush()


def writeBuildings(buildingsOriginal, timestamp) -> None:

    buildings = []

    for building in buildingsOriginal:
        powerConsumed = building["PowerInfo"]["PowerConsumed"]
        basePowerConsumed = building["PowerInfo"]["BaseProductionCalc"]
        if powerConsumed == -1:
            continue
        if basePowerConsumed <= 0:
            continue
        building["PowerInfo"]["BaseProductionCalc"] = (
            math.ceil(basePowerConsumed / 10) * 10
        )

        buildings.append(building)

    types = writeTypes(buildings)
    recipes = writeRecipes(buildings, types)
    buildingsNew = writeBuildingsAll(buildings, types, recipes)
    writeMeasurements(buildings, types, recipes, buildingsNew, timestamp)


def writeAll(webSocketJSON) -> None:
    beginning = time.time()
    buildings = webSocketJSON["Buildings"]
    circuits = webSocketJSON["Circuits"]
    timestamp = webSocketJSON["timestamp"]

    writeCircuits(circuits, timestamp)
    writeBuildings(buildings, timestamp)

    session.commit()
    print(f"written {time.time()}, took {time.time() - beginning}")


def stopDB() -> None:
    session.close()


session = None


def openDB(path) -> None:
    global session
    engine = create_engine(f"sqlite:///{path}")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
