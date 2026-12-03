"""Baselines trained on the same logged pairs; thresholds fixed in advance."""

import time

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import linear_kernel


class Baselines:
    def __init__(self, pairs, seed):
        texts, labels = zip(*pairs)
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), max_features=30000)
        self.matrix = self.vectorizer.fit_transform(texts)
        self.labels = np.asarray(labels)
        self.model = None
        if len(set(labels)) > 1:
            self.model = LogisticRegression(max_iter=500, random_state=seed).fit(
                self.matrix, labels
            )

    def route(self, text, method, teacher):
        started = time.perf_counter()
        tier, answer = "fallback", teacher(text)
        if method != "teacher-only":
            vector = self.vectorizer.transform([text])
            if method == "semantic-cache":
                # Fixed TF-IDF cosine nearest-neighbor proxy, explicitly not embeddings.
                similarities = linear_kernel(vector, self.matrix)[0]
                index = int(similarities.argmax())
                if similarities[index] >= 0.9:
                    tier, answer = "cache", str(self.labels[index])
            else:
                probs = (
                    self.model.predict_proba(vector)[0]
                    if self.model is not None
                    else np.array([1.0])
                )
                labels = self.model.classes_ if self.model is not None else [self.labels[0]]
                if method == "small-model" or probs.max() >= 0.9:
                    tier, answer = "model", str(labels[int(probs.argmax())])
        return answer, tier, (time.perf_counter() - started) * 1000
