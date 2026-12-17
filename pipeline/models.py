"""Database schema shared by the logger and the dashboard."""
from typing import List
from sqlalchemy import ForeignKey
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
)


class Base(DeclarativeBase):
    pass


class PowerMeasurement(Base):
    __tablename__ = "power_measurements"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    timestamp: Mapped[float] = mapped_column()
    circuit_id: Mapped[int] = mapped_column()
    circuit_group_id: Mapped[int] = mapped_column()
    power_consumption: Mapped[float] = mapped_column()
    max_power_consumption: Mapped[float] = mapped_column()


class Types(Base):
    __tablename__ = "building_types"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column()

    recipes_obj: Mapped[List["Recipes"]] = relationship(back_populates="type_obj")
    buildings_obj: Mapped[List["Buildings"]] = relationship(back_populates="type_obj")


class Recipes(Base):
    __tablename__ = "recipes"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    base_power_consumption: Mapped[float] = mapped_column()
    building_type: Mapped[int] = mapped_column(ForeignKey("building_types.id"))

    type_obj: Mapped["Types"] = relationship(back_populates="recipes_obj")
    buildings_obj: Mapped[List["Buildings"]] = relationship(back_populates="recipe_obj")


class Buildings(Base):
    __tablename__ = "buildings"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    recipe: Mapped[int] = mapped_column(ForeignKey("recipes.id"))
    building_type: Mapped[int] = mapped_column(ForeignKey("building_types.id"))
    overclock: Mapped[float] = mapped_column()
    production_multiplier: Mapped[float] = mapped_column()
    ingame_session_id: Mapped[str] = mapped_column()

    recipe_obj: Mapped["Recipes"] = relationship(back_populates="buildings_obj")
    type_obj: Mapped["Types"] = relationship(back_populates="buildings_obj")
    measurements_obj: Mapped[List["BuildingMeasurements"]] = relationship(
        back_populates="building_obj"
    )


class BuildingMeasurements(Base):
    __tablename__ = "building_measurements"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    timestamp: Mapped[float] = mapped_column()
    building: Mapped[int] = mapped_column(ForeignKey("buildings.id"))
    power_consumption: Mapped[float] = mapped_column()

    building_obj: Mapped["Buildings"] = relationship(back_populates="measurements_obj")
