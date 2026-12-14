import pandas as pd

from src.features.actions import add_action_features
from src.features.passes import add_pass_features
from src.features.zones import add_zone_features
from src.preprocessing.clean import clean_events


def prepare_events(raw: pd.DataFrame) -> pd.DataFrame:
    """Rohe Impect-Events eines Spiels aufbereiten: bereinigen, dann Zonen, Aktionstyp und Pass-Merkmale ergänzen."""
    # Nur nötige Spalten und echte Spielaktionen
    events = clean_events(raw)

    # Zone, Ballbesitz und Druck pro Event
    events = add_zone_features(events)

    # Kurzer Pass / mittlerer Pass / hoher Ball / langer Ball / Dribbling und Seite
    events = add_action_features(events)

    # Passrichtung, Erfolg und Ausgang der Pässe
    return add_pass_features(events)
