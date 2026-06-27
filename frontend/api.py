import httpx
import os

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

class APIClient:
    def __init__(self, base_url: str = API_BASE_URL):
        self.base_url = base_url

    def signup(self, username, email, password):
        try:
            response = httpx.post(
                f"{self.base_url}/auth/signup",
                json={"username": username, "email": email, "password": password},
                timeout=10.0
            )
            if response.status_code == 201:
                return {"success": True, "data": response.json()}
            else:
                detail = response.json().get("detail", "Signup failed")
                return {"success": False, "error": detail}
        except Exception as e:
            return {"success": False, "error": f"Connection error: {str(e)}"}

    def login(self, email, password):
        try:
            response = httpx.post(
                f"{self.base_url}/auth/login",
                json={"email": email, "password": password},
                timeout=10.0
            )
            if response.status_code == 200:
                return {"success": True, "data": response.json()}
            else:
                detail = response.json().get("detail", "Login failed")
                return {"success": False, "error": detail}
        except Exception as e:
            return {"success": False, "error": f"Connection error: {str(e)}"}

    def refresh(self, refresh_token):
        try:
            response = httpx.post(
                f"{self.base_url}/auth/refresh",
                json={"refresh_token": refresh_token},
                timeout=10.0
            )
            if response.status_code == 200:
                return {"success": True, "data": response.json()}
            else:
                detail = response.json().get("detail", "Token refresh failed")
                return {"success": False, "error": detail}
        except Exception as e:
            return {"success": False, "error": f"Connection error: {str(e)}"}

    def _get_headers(self, token):
        return {"Authorization": f"Bearer {token}"}

    def get_conversations(self, token):
        try:
            response = httpx.get(
                f"{self.base_url}/conversations",
                headers=self._get_headers(token),
                timeout=10.0
            )
            if response.status_code == 200:
                return {"success": True, "data": response.json()}
            elif response.status_code == 401:
                return {"success": False, "unauthorized": True, "error": "Session expired"}
            else:
                return {"success": False, "error": response.json().get("detail", "Failed to load conversations")}
        except Exception as e:
            return {"success": False, "error": f"Connection error: {str(e)}"}

    def create_conversation(self, token, title):
        try:
            response = httpx.post(
                f"{self.base_url}/conversations",
                headers=self._get_headers(token),
                json={"title": title},
                timeout=10.0
            )
            if response.status_code == 201:
                return {"success": True, "data": response.json()}
            elif response.status_code == 401:
                return {"success": False, "unauthorized": True, "error": "Session expired"}
            else:
                return {"success": False, "error": response.json().get("detail", "Failed to create conversation")}
        except Exception as e:
            return {"success": False, "error": f"Connection error: {str(e)}"}

    def update_conversation(self, token, conversation_id, title):
        try:
            response = httpx.patch(
                f"{self.base_url}/conversations/{conversation_id}",
                headers=self._get_headers(token),
                json={"title": title},
                timeout=10.0
            )
            if response.status_code == 200:
                return {"success": True, "data": response.json()}
            elif response.status_code == 401:
                return {"success": False, "unauthorized": True, "error": "Session expired"}
            else:
                return {"success": False, "error": response.json().get("detail", "Failed to rename conversation")}
        except Exception as e:
            return {"success": False, "error": f"Connection error: {str(e)}"}

    def get_conversation_history(self, token, conversation_id):
        try:
            response = httpx.get(
                f"{self.base_url}/conversations/{conversation_id}",
                headers=self._get_headers(token),
                timeout=10.0
            )
            if response.status_code == 200:
                return {"success": True, "data": response.json()}
            elif response.status_code == 401:
                return {"success": False, "unauthorized": True, "error": "Session expired"}
            else:
                return {"success": False, "error": response.json().get("detail", "Failed to load conversation history")}
        except Exception as e:
            return {"success": False, "error": f"Connection error: {str(e)}"}

    def ask_question(self, token, conversation_id, content):
        try:
            response = httpx.post(
                f"{self.base_url}/conversations/{conversation_id}/ask",
                headers=self._get_headers(token),
                json={"content": content},
                timeout=60.0
            )
            if response.status_code == 200:
                return {"success": True, "data": response.json()}
            elif response.status_code == 401:
                return {"success": False, "unauthorized": True, "error": "Session expired"}
            else:
                return {"success": False, "error": response.json().get("detail", "Failed to get AI response")}
        except Exception as e:
            return {"success": False, "error": f"Connection error: {str(e)}"}

    def ask_question_stream(self, token, conversation_id, content):
        headers = self._get_headers(token)
        try:
            with httpx.Client() as client:
                with client.stream(
                    "POST",
                    f"{self.base_url}/conversations/{conversation_id}/ask/stream",
                    headers=headers,
                    json={"content": content},
                    timeout=60.0
                ) as response:
                    if response.status_code == 401:
                        yield {"success": False, "unauthorized": True, "error": "Session expired"}
                        return
                    elif response.status_code != 200:
                        response.read()
                        detail = response.json().get("detail", "Streaming failed")
                        yield {"success": False, "error": detail}
                        return
                    
                    for line in response.iter_lines():
                        if line:
                            yield {"success": True, "data": line}
        except Exception as e:
            yield {"success": False, "error": f"Connection error: {str(e)}"}

    def upload_document(self, token, conversation_id, title, file_name, file_bytes):
        try:
            files = {
                "file": (file_name, file_bytes, "application/octet-stream")
            }
            data = {
                "title": title,
                "uploaded_at_conversation_id": str(conversation_id)
            }
            response = httpx.post(
                f"{self.base_url}/documents/upload",
                headers=self._get_headers(token),
                data=data,
                files=files,
                timeout=60.0
            )
            if response.status_code == 201:
                return {"success": True, "data": response.json()}
            elif response.status_code == 401:
                return {"success": False, "unauthorized": True, "error": "Session expired"}
            else:
                return {"success": False, "error": response.json().get("detail", "Failed to upload document")}
        except Exception as e:
            return {"success": False, "error": f"Connection error: {str(e)}"}
