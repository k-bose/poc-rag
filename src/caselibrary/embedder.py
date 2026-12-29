from . import config as cfg

_MODEL = None


def get_model():
    global _MODEL
    if _MODEL is None:
        from sentence_transformers import SentenceTransformer

        _MODEL = SentenceTransformer(cfg.EMBED_MODEL, device="cpu")
    return _MODEL


def embed(texts):
    model = get_model()
    return model.encode(texts, normalize_embeddings=True)
