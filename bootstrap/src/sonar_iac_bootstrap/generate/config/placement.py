"""The placement policy: which folder of data/projects a SonarQube project goes to."""

import re
from datetime import datetime

from sonar_iac.common import Json
from sonar_iac_bootstrap.settings import Settings

CLEANUP = "_cleanup"
CONFLICT = "_conflict"
UNOWNED = "_unowned"


def clean_folder(name: str) -> str:
    return re.sub(r"[^a-z0-9_]", "_", name.lower())


class Placement:
    def __init__(self, settings: Settings, properties: Json, now: datetime) -> None:
        self.settings, self.properties, self.now = settings, properties, now

    def of(self, p: Json) -> tuple[str, str]:
        """(folder, why; "" for a service folder): _cleanup, _conflict, _unowned, s<service_id> - first wins
        (a stale project is a cleanup candidate even if owned)."""
        last = p.get("lastAnalysisDate")
        if last is None:
            return CLEANUP, "never analyzed"
        age = (self.now - datetime.strptime(last, "%Y-%m-%dT%H:%M:%S%z")).days
        if age > self.settings.cleanup_after_days:
            return CLEANUP, f"last analysis {last[:10]} ({age} days before the fetch)"
        props = self.properties.get(p["key"])
        if props and props.get("conflict"):
            return CONFLICT, props["conflict"]
        if props is None:
            return UNOWNED, "no matching GitHub repository (reports/match.md)"
        if not props.get("service_id"):
            return UNOWNED, "GitHub repository has no service_id"
        return clean_folder("s" + props["service_id"]), ""
