from app.services.anomaly import detect_anomalies
from app.skills.registry import skill


@skill("detect_anomalies")
async def detect_anomalies_skill(items: list[dict]) -> list[dict]:
    anomalies = detect_anomalies(items)
    for entry in anomalies:
        items[entry["index"]]["anomalies"] = entry["anomalies"]
    return anomalies
