"""Shared KMeans protocol for synthetic records."""
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler


def create_model(n_clusters=2, **kwargs):
    settings = {
        "n_clusters": n_clusters,
        "init": "k-means++",
        "n_init": 10,
        "random_state": 42,
        "algorithm": "lloyd",
    }
    settings.update(kwargs)
    return KMeans(**settings)


def assign_cluster(validated, reference, fields):
    """Fit the scaler and centers only on reference rows."""
    if validated["flags"]:
        return None
    samples = [tuple(row[key] for key in fields) for row in reference["valid"]]
    if len(set(samples)) < 2:
        return None
    scaler = StandardScaler()
    model = create_model().fit(scaler.fit_transform(samples))
    observations = [[validated["values"][key] for key in fields]]
    return int(model.predict(scaler.transform(observations))[0])
