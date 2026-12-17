"""Layout of the dashboard."""
from dash import dcc, html
from models import *

from dash import html, dcc


def getLayout(session):
    return (
        html.Div(
            id="mainDiv",
            style={"height": "100vh", "margin": "0", "width": "100%"},
            children=[
                html.Div(
                    id="GraphDiv",
                    children=[dcc.Graph(id="mainGraph")],
                    style={"height": "auto"},
                ),
                html.Div(
                    id="ControlComponents",
                    children=[
                        dcc.Checklist(
                            id="buildingSelector",
                            options=[
                                r[0] for r in session.query(Types.name).distinct().all()
                            ],
                            inline=True,
                            value=[
                                r[0] for r in session.query(Types.name).distinct().all()
                            ],
                        ),
                        html.Br(),
                        html.Div(
                            style={
                                "display": "flex",
                                "width": "100%",
                                "height": "auto",
                            },
                            children=[
                                html.Button(
                                    "Continuous Measurements",
                                    id="showContinous",
                                    n_clicks=0,
                                    style={"width": "50%"},
                                ),
                                html.Button(
                                    "Static View",
                                    id="showStatic",
                                    n_clicks=0,
                                    style={"width": "50%"},
                                ),
                            ],
                        ),
                        html.Div(
                            id="continousComponents",
                            style={"display": "block"},
                            children=[
                                dcc.Input(
                                    id="trackSeconds",
                                    type="number",
                                    value="120",
                                    debounce=True,
                                ),
                                html.Label("Seconds to Display"),
                            ],
                        ),
                        html.Div(
                            id="staticComponents",
                            style={"display": "none"},
                            children=[
                                dcc.RangeSlider(
                                    id="staticTimeRange",
                                    min=0,
                                    max=100,
                                    step=1,
                                    value=[5, 15],
                                    marks=None,
                                )
                            ],
                        ),
                    ],
                    style={"height": "auto"},
                ),
            ],
        ),
        dcc.Interval(id="updateInterval", interval=2500, n_intervals=0),
        dcc.Store(id="displayMode", data="continous"),
    )
