
from pathlib import Path
import streamlit.components.v1 as components

COMPONENT_PATH = (
    Path(__file__).resolve().parent
    / "gps_widget"
)

gps_component = components.declare_component(
    "vayu_device_location",
    path=str(COMPONENT_PATH)
)


def get_device_location():

    return gps_component(
        key="vayu_gps",
        default=None
    )
