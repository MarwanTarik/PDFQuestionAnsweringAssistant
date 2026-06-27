import json
from uuid import UUID
from sqlalchemy.orm import Session
from google import genai
from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue

from src.config import gemini_config, qdrant_config
from src.models.conversations import Conversations
from src.models.messages import Messages
from src.repositories.postgres.conversations_repository import ConversationRepository
from src.repositories.postgres.messages_repository import MessagesRepository
from src.repositories.qdrant.vector_document_repository import VectorDocumentRepository


class ConversationsService:
    def __init__(self, db: Session, qdrant_client: QdrantClient, gemini_client: genai.Client):
        self.db = db
        self.conversation_repository = ConversationRepository(db)
        self.messages_repository = MessagesRepository(db)
        self.vector_document_repository = VectorDocumentRepository(qdrant_client, qdrant_config.collection_name)
        self.gemini_client = gemini_client

    def create_conversation(self, title: str, user_id: UUID) -> Conversations:
        return self.conversation_repository.create({
            "title": title,
            "user_id": user_id
        })

    def get_conversations(self, user_id: UUID) -> list[Conversations]:
        return self.conversation_repository.get_by_user_id(user_id)

    def get_conversation_history(self, conversation_id: UUID, user_id: UUID) -> Conversations:
        conversation = self.conversation_repository.get_by_id(conversation_id)
        if not conversation:
            raise ValueError("Conversation not found")
        if conversation.user_id != user_id:
            raise ValueError("Unauthorized to access this conversation")
        
        # Attach messages
        messages = self.messages_repository.get_by_conversation_id(conversation_id)
        conversation.messages = messages
        return conversation

    def ask_question(self, conversation_id: UUID, user_id: UUID, content: str) -> tuple[str, list[str]]:
        # 1. Verify conversation exists and is owned by the user
        conversation = self.conversation_repository.get_by_id(conversation_id)
        if not conversation:
            raise ValueError("Conversation not found")
        if conversation.user_id != user_id:
            raise ValueError("Unauthorized to access this conversation")

        # 2. Save user message to Postgres
        self.messages_repository.create_message({
            "conversation_id": conversation_id,
            "content": content,
            "role": "user"
        })

        # 3. Generate embedding for user query
        try:
            embed_response = self.gemini_client.models.embed_content(
                model="gemini-embedding-2",
                contents=content
            )
            query_vector = embed_response.embeddings[0].values # type: ignore
        except Exception as e:
            raise RuntimeError(f"Embedding failed: {e}")

        # 4. Search Qdrant, filtered by user_id
        query_filter = Filter(
            must=[
                FieldCondition(
                    key="user_id",
                    match=MatchValue(value=str(user_id))
                )
            ]
        )
        
        search_result = self.vector_document_repository.search(
            query_vector=query_vector,
            top_k=5,
            query_filter=query_filter
        )
        
        contexts = search_result.contexts or []
        sources = list(search_result.sources or [])

        # 5. Fetch past messages for history (up to last 10 previous messages)
        past_messages = self.messages_repository.get_by_conversation_id(conversation_id)
        history_text = ""
        # Get all messages except the last one (which is the current question we just added)
        prev_messages = past_messages[:-1] if len(past_messages) > 1 else []
        for msg in prev_messages[-10:]:
            role_name = "User" if msg.role == "user" else "Assistant"
            history_text += f"{role_name}: {msg.content}\n"

        # 6. Formulate prompt & call Gemini
        context_text = "\n\n".join(contexts) if contexts else "No relevant document context found."
        
        prompt = f"""You are a helpful assistant answering questions about legal documents.
                    Use the following pieces of retrieved context and conversation history to answer the question.
                    If you don't know the answer, say that you don't know. Keep your answer concise and relevant to the question.

                    Context:
                    {context_text}

                    Conversation History:
                    {history_text}

                    Question: {content}
                    Answer:"""

        try:
            response = self.gemini_client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt
            )
            answer = response.text or "I don't know."
        except Exception as e:
            answer = f"Error generating answer: {e}"

        # 7. Save assistant reply to Postgres
        self.messages_repository.create_message({
            "conversation_id": conversation_id,
            "content": answer,
            "role": "assistant"
        })

        return answer, sources

    def ask_question_stream(self, conversation_id: UUID, user_id: UUID, content: str):
        # 1. Verify conversation exists and is owned by the user
        conversation = self.conversation_repository.get_by_id(conversation_id)
        if not conversation:
            raise ValueError("Conversation not found")
        if conversation.user_id != user_id:
            raise ValueError("Unauthorized to access this conversation")

        # 2. Save user message to Postgres
        self.messages_repository.create_message({
            "conversation_id": conversation_id,
            "content": content,
            "role": "user"
        })

        # 3. Generate embedding for user query
        try:
            embed_response = self.gemini_client.models.embed_content(
                model="gemini-embedding-2",
                contents=content
            )
            query_vector = embed_response.embeddings[0].values
        except Exception as e:
            raise RuntimeError(f"Embedding failed: {e}")

        # 4. Search Qdrant, filtered by user_id
        query_filter = Filter(
            must=[
                FieldCondition(
                    key="user_id",
                    match=MatchValue(value=str(user_id))
                )
            ]
        )
        
        search_result = self.vector_document_repository.search(
            query_vector=query_vector,
            top_k=5,
            query_filter=query_filter
        )
        
        contexts = search_result.contexts or []
        sources = list(search_result.sources or [])

        # 5. Fetch past messages for history (up to last 10 previous messages)
        past_messages = self.messages_repository.get_by_conversation_id(conversation_id)
        history_text = ""
        prev_messages = past_messages[:-1] if len(past_messages) > 1 else []
        for msg in prev_messages[-10:]:
            role_name = "User" if msg.role == "user" else "Assistant"
            history_text += f"{role_name}: {msg.content}\n"

        # 6. Formulate prompt & call Gemini
        context_text = "\n\n".join(contexts) if contexts else "No relevant document context found."
        
        prompt = f"""You are a helpful assistant answering questions about legal documents.
                    Use the following pieces of retrieved context and conversation history to answer the question.
                    If you don't know the answer, say that you don't know. Keep your answer concise and relevant to the question.

                    Context:
                    {context_text}

                    Conversation History:
                    {history_text}

                    Question: {content}
                    Answer:"""

        def stream_generator():
            # Yield sources first
            yield json.dumps({"sources": sources}) + "\n"
            
            full_answer = []
            try:
                response_stream = self.gemini_client.models.generate_content_stream(
                    model="gemini-2.5-flash",
                    contents=prompt
                )
                for chunk in response_stream:
                    chunk_text = chunk.text or ""
                    full_answer.append(chunk_text)
                    yield json.dumps({"text": chunk_text}) + "\n"
            except Exception as e:
                err_msg = f"Error generating answer: {e}"
                full_answer.append(err_msg)
                yield json.dumps({"text": err_msg}) + "\n"

            # Save assistant reply to Postgres
            final_answer = "".join(full_answer)
            self.messages_repository.create_message({
                "conversation_id": conversation_id,
                "content": final_answer,
                "role": "assistant"
            })

        return stream_generator()

    def search_documents(self, user_id: UUID, query: str, top_k: int = 5) -> dict:
        # Generate embedding for query
        try:
            embed_response = self.gemini_client.models.embed_content(
                model="gemini-embedding-2",
                contents=query
            )
            query_vector = embed_response.embeddings[0].values
        except Exception as e:
            raise RuntimeError(f"Embedding failed: {e}")

        # Search Qdrant, filtered by user_id
        query_filter = Filter(
            must=[
                FieldCondition(
                    key="user_id",
                    match=MatchValue(value=str(user_id))
                )
            ]
        )
        
        search_result = self.vector_document_repository.search(
            query_vector=query_vector,
            top_k=top_k,
            query_filter=query_filter
        )
        
        return {
            "contexts": search_result.contexts or [],
            "sources": list(search_result.sources or [])
        }

    def update_conversation(self, conversation_id: UUID, user_id: UUID, title: str) -> Conversations:
        conversation = self.conversation_repository.get_by_id(conversation_id)
        if not conversation:
            raise ValueError("Conversation not found")
        if conversation.user_id != user_id:
            raise ValueError("Unauthorized to access this conversation")
        return self.conversation_repository.update(conversation_id, {"title": title})
