from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct, VectorParams, Distance
from src.repositories.qdrant.base_repository import BaseRepository
from src.types.vector_search_result_type import VectorSearchResultType


class VectorDocumentRepository(BaseRepository):
    def __init__(self, qdrant_client: QdrantClient, collection_name: str):
        super().__init__(qdrant_client)
        self.collection_name = collection_name
        self.create_collection(collection_name, dimensions=3072)
        
    def get_collection(self, collection_name: str):
        return self.qdrant_client.get_collection(collection_name)

    def create_collection(self, collection_name: str, dimensions: int = 4078):
        if not self.qdrant_client.collection_exists(collection_name):
            self.qdrant_client.recreate_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=dimensions, distance=Distance.COSINE)
            )

    def delete_collection(self, collection_name: str):
        self.qdrant_client.delete_collection(collection_name=collection_name)


    def upsert(self, ids, vectors, payloads):
        points = [PointStruct(id=ids[i], vector=vectors[i], payload=payloads[i]) for i in range(len(vectors))]

        self.qdrant_client.upsert(
            collection_name=self.collection_name,
            points=points
        )

    def search(self, query_vector, top_k=5, query_filter=None):
        response = self.qdrant_client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            query_filter=query_filter,
            limit=top_k
        )

        contexts = []
        sources = set()

        for point in response.points:
            payload = getattr(point, 'payload', None)
            text = payload.get('text') if payload else None
            title = payload.get('title') if payload else None
            source = payload.get('source') if payload else None
            if text:
                contexts.append(text)
                sources.add(title or source)
                
        return VectorSearchResultType(contexts=contexts, sources=sources)