class VectorSearchResultType:
    def __init__(self, contexts: list[str], sources: set[str]):
        self.contexts = contexts
        self.sources = sources
    