import os

DEFAULT_EMBED_MODEL = "sentence-transformers/embeddinggemma-300m-medical"

_MODEL = None


def get_model():
    global _MODEL
    if _MODEL is None:
        from sentence_transformers import SentenceTransformer

        name = os.environ.get("EMBED_MODEL") or DEFAULT_EMBED_MODEL
        _MODEL = SentenceTransformer(name, device="cpu")
    return _MODEL


def embed(texts):
    model = get_model()
    return model.encode(texts, normalize_embeddings=True)
