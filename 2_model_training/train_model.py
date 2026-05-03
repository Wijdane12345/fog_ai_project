import numpy as np
import joblib
import os
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

def generate_normal_data(n=2000):
    np.random.seed(42)
    t = np.linspace(0, 4 * np.pi, n)
    temperature = 22 + 4 * np.sin(t) + np.random.normal(0, 0.5, n)
    humidity    = 55 + 8 * np.sin(t + 1) + np.random.normal(0, 1.0, n)
    return np.column_stack([temperature, humidity])

def train_model():
    print("🔧 Génération des données normales...")
    X_train = generate_normal_data(2000)

    print(f"   Température : {X_train[:,0].min():.1f}°C → {X_train[:,0].max():.1f}°C")
    print(f"   Humidité    : {X_train[:,1].min():.1f}%  → {X_train[:,1].max():.1f}%")

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_train)

    print("\n🤖 Entraînement du modèle Isolation Forest...")
    model = IsolationForest(
        n_estimators  = 100,
        contamination = 0.05,
        random_state  = 42,
        n_jobs        = -1
    )
    model.fit(X_scaled)

    print("\n🧪 Test du modèle :")
    test_cases = [
        ([22.5, 55.0], "Normal"),
        ([23.0, 58.0], "Normal"),
        ([38.0, 55.0], "Anomalie (temp haute)"),
        ([10.0, 55.0], "Anomalie (temp basse)"),
        ([22.0, 95.0], "Anomalie (humidité haute)"),
        ([22.0, 10.0], "Anomalie (humidité basse)"),
    ]

    for values, label in test_cases:
        x = scaler.transform([values])
        pred = model.predict(x)[0]
        score = model.score_samples(x)[0]
        result = "✅ Normal" if pred == 1 else "🚨 ANOMALIE"
        print(f"   {result} | score={score:.3f} | {label}")

    os.makedirs("model", exist_ok=True)
    joblib.dump(model,  "model/isolation_forest.pkl")
    joblib.dump(scaler, "model/scaler.pkl")
    print("\n✅ Modèle sauvegardé dans model/")

if __name__ == "__main__":
    train_model()
    