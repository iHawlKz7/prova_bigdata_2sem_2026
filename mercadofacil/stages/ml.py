"""Estágio ml: árvore de decisão com a configuração exigida."""
import pandas as pd
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

from mercadofacil.common import resolve, write_json

FEATURES = ["price", "price_ratio", "user_bucket"]  # event_type_idx = vazamento do rótulo


def compute(path):
    df = pd.read_parquet(path)
    X, y = df[FEATURES], df["converteu"]
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, random_state=42, shuffle=True)
    model = DecisionTreeClassifier(random_state=42).fit(Xtr, ytr)
    return round(float(accuracy_score(yte, model.predict(Xte))), 4)


def run(input_path, output_path):
    write_json(output_path, {"accuracy": compute(resolve(input_path, "features.parquet"))})
