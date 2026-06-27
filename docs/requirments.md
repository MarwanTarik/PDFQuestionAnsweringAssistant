# 1. Project Overview: AI-Powered Legal Document Assistant

# 1.1. Abstract
In the fast-paced legal-tech environment, professionals are burdened with reviewing an overwhelming volume of extensive legal agreements and policy documents daily. This project aims to develop an AI-powered Question Answering (QA) Assistant designed to streamline document analysis. By allowing users to interrogate lengthy documents using natural language, the system will drastically reduce manual review times and surface critical information instantly.

# 1.2. Problem Statement
Legal professionals currently spend a disproportionate amount of billable hours manually reading, parsing, and searching through dense legal documents to find specific clauses, terms, or obligations. This manual process is not only time-consuming and costly but also susceptible to human error and fatigue, ultimately bottlenecking operational efficiency.

# 1.3 Porposed Solution
The system will implement a Retrieval-Augmented Generation (RAG) architecture. Instead of relying purely on a model's pre-trained knowledge, the system will dynamically extract relevant segments from the user's uploaded legal document and inject them into the LLM prompt context to ensure highly accurate, context-grounded responses.

# 2. Functional Requirments

## 2.1 Authentication Manager
### 2.1.1 Abstract
This module manages secure access to the application, ensuring that user accounts and uploaded legal documents remain strictly protected.

---

### 2.1.2 Requirments
* **AUTH-REQ001 (User Registration)**: Users must be able to create a new account using a valid email address and a secure password.
* **AUTH-REQ002 (User Authentication)**: Registered users must be able to securely log into the system using their established credentials.
* **AUTH-REQ003 (Security Standards)**: The system must enforce secure authentication protocols, including password encryption (hashing) and secure session management (JWT tokens).

---

## 2.2 Upload Documents 

* **DOCS-REQ004:** Allow the user to upload legal documents in `.pdf` and `.docx` formats.
* **DOCS-REQ005:** Store these documents for later use.

---

## 2.3 AI Assistant

* **AI-ASSIST-REQ006:** Implement an AI assistant that responds based on the uploaded legal documents.
* **AI-ASSIST-REQ007:** Save the conversation history.
* **AI-ASSIST-REQ008:** Allow the user to retrieve and view all of their past conversation history.