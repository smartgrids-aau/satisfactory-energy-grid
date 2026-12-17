"""Dashboard: plots the power draw of the recorded buildings."""
import argparse
import sys

from sqlalchemy import create_engine, engine
from sqlalchemy.orm import sessionmaker
from models import *
from layout import getLayout

import pandas as pd
import plotly.express as px
from dash import Input, Output, dash, callback

parser = argparse.ArgumentParser(description="Dashboard for a recording.")
parser.add_argument("--db", default="recording.sqlite", help="SQLite file to read")
args = parser.parse_args()
engine = create_engine(f"sqlite:///{args.db}")

Base.metadata.create_all(engine)

Session = sessionmaker(bind=engine)
session = Session()


app = dash.Dash()
app.layout = getLayout(session)


first = (
    session.query(BuildingMeasurements.timestamp)
    .order_by(BuildingMeasurements.timestamp.asc())
    .first()
)
if first is None:
    sys.exit(f"No measurements in {args.db}. Start the logger first.")
measurementStart = first[0]


@callback(
    [
        Output("mainGraph", "figure"),
        Output("updateInterval", "disabled"),
        Output("staticTimeRange", "max"),
    ],
    Input("displayMode", "data"),
    Input("updateInterval", "n_intervals"),
    Input("buildingSelector", "value"),
    Input("trackSeconds", "value"),
    Input("staticTimeRange", "value"),
)
def updateFigure(mode, n, selectedMachines, trackSeconds, rangeValues):
    disableInterval = -1
    timespan = -1
    beginningTime = -1
    cutoffTime = -1

    newestTime = (
        session.query(BuildingMeasurements.timestamp)
        .order_by(BuildingMeasurements.timestamp.desc())
        .first()
    )[0]

    if mode == "continous":
        disableInterval = False
        beginningTime = newestTime
        timespan = int(trackSeconds)
        cutoffTime = beginningTime - timespan
        disableInterval = False
    elif mode == "static":
        rangeLower, rangeHigher = rangeValues
        disableInterval = True
        beginningTime = rangeHigher + measurementStart
        cutoffTime = rangeLower + measurementStart
        disableInterval = True

    df = pd.read_sql(
        session.query(
            BuildingMeasurements.timestamp,
            BuildingMeasurements.power_consumption,
            Buildings.ingame_session_id,
            Types.name,
        )
        .select_from(BuildingMeasurements)
        .join(Buildings)
        .join(Types)
        .where(BuildingMeasurements.timestamp > cutoffTime)
        .where(BuildingMeasurements.timestamp < beginningTime)
        .where(Types.name.in_(selectedMachines))
        .statement,
        engine,
    )

    fig = px.line(df, x="timestamp", y="power_consumption", color="ingame_session_id")

    totalPowerDraw = df.groupby("timestamp")["power_consumption"].sum().reset_index()
    fig.add_scattergl(
        x=totalPowerDraw["timestamp"],
        y=totalPowerDraw["power_consumption"],
        name="Total Power Consumption",
        mode="lines",
    )
    return fig, disableInterval, newestTime - measurementStart


@callback(
    [
        Output("continousComponents", "style", allow_duplicate=True),
        Output("staticComponents", "style", allow_duplicate=True),
        Output("displayMode", "data", allow_duplicate=True),
    ],
    Input("showContinous", "n_clicks"),
    prevent_initial_call=True,
)
def showContinous(continousButtonCall):
    return {"display": "block"}, {"display": "none"}, "continous"


@callback(
    [
        Output("staticComponents", "style", allow_duplicate=True),
        Output("continousComponents", "style", allow_duplicate=True),
        Output("displayMode", "data", allow_duplicate=True),
    ],
    Input("showStatic", "n_clicks"),
    prevent_initial_call=True,
)
def showStatic(staticButtonCall):
    return {"display": "block"}, {"display": "none"}, "static"


if __name__ == "__main__":
    app.run()

session.close()
