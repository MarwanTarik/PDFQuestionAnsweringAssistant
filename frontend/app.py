import streamlit as st
import time
from api import APIClient

# Page configuration
st.set_page_config(
    page_title="Suits - AI Legal Assistant",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize API Client
if "api_client" not in st.session_state:
    st.session_state.api_client = APIClient()

api = st.session_state.api_client

# Initialize session state variables
if "token" not in st.session_state:
    st.session_state.token = None
if "user" not in st.session_state:
    st.session_state.user = None
if "current_conversation_id" not in st.session_state:
    st.session_state.current_conversation_id = None
if "conversations" not in st.session_state:
    st.session_state.conversations = []
if "auth_action" not in st.session_state:
    st.session_state.auth_action = "login"
if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []
if "sources_for_last_answer" not in st.session_state:
    st.session_state.sources_for_last_answer = None
if "uploader_version" not in st.session_state:
    st.session_state.uploader_version = 0

# Restore session from query parameters across page reloads
if not st.session_state.token and "token" in st.query_params:
    st.session_state.token = st.query_params["token"]
    st.session_state.user = {
        "username": st.query_params.get("username", "User"),
        "email": st.query_params.get("email", ""),
        "id": ""
    }

# Theme Configuration (Strictly Premium Emerald/Dark Theme)
primary_color = "#10B981"
primary_hover = "#059669"
bg_app = "#09090B"
bg_sidebar = "#18181B"
bg_card = "#18181B"
border_color = "#27272A"
text_primary = "#FAFAFA"
text_secondary = "#A1A1AA"
text_muted = "#71717A"
shadow = "0 10px 15px -3px rgba(0, 0, 0, 0.5), 0 4px 6px -2px rgba(0, 0, 0, 0.5)"

st.markdown(f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700&display=swap');

    .stApp {{
        background-color: {bg_app} !important;
        color: {text_primary} !important;
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    }}
    
    /* Force text colors globally for all text wrapper elements */
    h1, h2, h3, h4, h5, h6, p, span, label, li, small, .stMarkdown, .stText, .stCaption {{
        color: {text_primary} !important;
    }}
    
    /* Secondary/Muted text selections */
    .stCaption, p[style*="font-size:0.85rem"], .auth-subtitle, .divider + p {{
        color: {text_secondary} !important;
    }}
    
    /* Center aligning title/auth forms */
    .auth-container {{
        max-width: 450px;
        margin: 80px auto;
        padding: 40px;
        background-color: {bg_card};
        border: 1px solid {border_color};
        border-radius: 16px;
        box-shadow: {shadow};
    }}
    
    .auth-title {{
        text-align: center;
        font-size: 2.25rem;
        font-weight: 700;
        margin-bottom: 8px;
        color: {primary_color};
        letter-spacing: -0.05em;
    }}
    
    .auth-subtitle {{
        text-align: center;
        font-size: 0.9rem;
        color: {text_secondary};
        margin-bottom: 24px;
    }}

    /* Sidebar customize */
    section[data-testid="stSidebar"] {{
        background-color: {bg_sidebar} !important;
        border-right: 1px solid {border_color} !important;
    }}
    
    section[data-testid="stSidebar"] div.stButton > button {{
        width: 100%;
        text-align: left;
        justify-content: flex-start;
        background-color: {bg_card} !important;
        color: {text_primary} !important;
        border: 1px solid {border_color} !important;
        border-radius: 8px !important;
        padding: 8px 12px !important;
        font-weight: 500 !important;
        transition: all 0.2s ease-in-out !important;
    }}
    
    section[data-testid="stSidebar"] div.stButton > button:hover {{
        background-color: {border_color} !important;
        color: {text_primary} !important;
        border-color: {text_muted} !important;
    }}

    section[data-testid="stSidebar"] div.stButton > button:active {{
        background-color: {primary_color}15 !important;
        color: {primary_color} !important;
    }}

    /* User details card */
    .user-card {{
        background-color: {bg_app} !important;
        border: 1px solid {border_color} !important;
        border-radius: 10px !important;
        padding: 14px !important;
        margin-bottom: 20px !important;
    }}

    /* Styled alert/notif */
    div[data-testid="stNotification"] {{
        background-color: {bg_card} !important;
        border: 1px solid {border_color} !important;
        color: {text_primary} !important;
        border-radius: 8px !important;
    }}
    
    /* Container styling for st.container(border=True) as login/signup card */
    div[data-testid="stVerticalBlockBorder"] {{
        background-color: {bg_card} !important;
        border: 1px solid {border_color} !important;
        border-radius: 16px !important;
        padding: 32px !important;
        box-shadow: {shadow} !important;
    }}

    /* Input fields and labels styling */
    div[data-testid="stTextInput"] input, 
    div[data-testid="stTextArea"] textarea,
    div[data-testid="stChatInput"] textarea {{
        background-color: {bg_card} !important;
        color: {text_primary} !important;
        border: 1px solid {border_color} !important;
        border-radius: 8px !important;
    }}
    
    div[data-testid="stTextInput"] input:focus, 
    div[data-testid="stTextArea"] textarea:focus,
    div[data-testid="stChatInput"] textarea:focus {{
        border-color: {primary_color} !important;
        box-shadow: 0 0 0 2px {primary_color}20 !important;
    }}

    /* Fix chat input container styling */
    div[data-testid="stChatInput"] {{
        border: 1px solid {border_color} !important;
        border-radius: 12px !important;
        background-color: {bg_card} !important;
        padding: 4px !important;
    }}

    /* Primary buttons styling */
    div.stButton > button[kind="primary"] {{
        background-color: {primary_color} !important;
        color: white !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        transition: all 0.2s ease !important;
        width: 100% !important;
    }}
    div.stButton > button[kind="primary"]:hover {{
        background-color: {primary_hover} !important;
        transform: translateY(-1px);
        box-shadow: {shadow};
    }}
    div.stButton > button[kind="primary"]:active {{
        transform: translateY(0);
    }}
    
    /* Secondary buttons styling */
    div.stButton > button[kind="secondary"] {{
        background-color: transparent !important;
        color: {text_secondary} !important;
        border: 1px solid {border_color} !important;
        border-radius: 8px !important;
        font-weight: 500 !important;
        transition: all 0.2s ease !important;
        width: 100% !important;
    }}
    div.stButton > button[kind="secondary"]:hover {{
        background-color: {border_color} !important;
        color: {text_primary} !important;
        border-color: {text_muted} !important;
    }}

    /* Chat area custom spacing */
    .chat-header {{
        border-bottom: 1px solid {border_color};
        padding-bottom: 15px;
        margin-bottom: 20px;
    }}

    /* Clean Dividers */
    .divider {{
        height: 1px;
        background-color: {border_color};
        margin: 20px 0;
    }}
    
    /* Streamlit expander customization */
    div[data-testid="stExpander"] {{
        background-color: {bg_card} !important;
        border: 1px solid {border_color} !important;
        border-radius: 8px !important;
        box-shadow: none !important;
        color: {text_primary} !important;
    }}
    
    div[data-testid="stExpander"] summary span {{
        color: {text_primary} !important;
    }}

    /* File uploader styling */
    div[data-testid="stFileUploader"] {{
        border: 1px dashed {border_color} !important;
        padding: 10px !important;
        border-radius: 8px !important;
        background-color: {bg_app} !important;
        color: {text_primary} !important;
    }}
    
    div[data-testid="stFileUploader"] section {{
        background-color: {bg_card} !important;
        color: {text_primary} !important;
    }}

    /* Chat message container styling */
    div[data-testid="stChatMessage"] {{
        background-color: {bg_card} !important;
        border: 1px solid {border_color} !important;
        border-radius: 8px !important;
        color: {text_primary} !important;
        padding: 12px 16px !important;
        margin-bottom: 12px !important;
    }}
    
    /* Fix native Streamlit Chat message User/Assistant backgrounds in Light mode */
    div[data-testid="stChatMessageUser"] {{
        background-color: {border_color} !important;
    }}
    
    /* Streamlit's toggles and checkboxes text color */
    div[data-testid="stToggle"] label p {{
        color: {text_primary} !important;
    }}
    
    /* Scrollbar */
    ::-webkit-scrollbar {{
        width: 6px;
        height: 6px;
    }}
    ::-webkit-scrollbar-track {{
        background: {bg_app};
    }}
    ::-webkit-scrollbar-thumb {{
        background: {border_color};
        border-radius: 3px;
    }}
    ::-webkit-scrollbar-thumb:hover {{
        background: {text_muted};
    }}
</style>
""", unsafe_allow_html=True)

# Helper function to clear sessions
def logout():
    st.session_state.token = None
    st.session_state.user = None
    st.session_state.current_conversation_id = None
    st.session_state.conversations = []
    st.session_state.chat_messages = []
    st.session_state.sources_for_last_answer = None
    st.query_params.clear()
    st.rerun()

# ----------------- AUTHENTICATION PAGE -----------------
if not st.session_state.token:
    # Inject CSS to center the box and hide sidebar when not logged in
    st.markdown(f"""
    <style>
        /* Center the stApp container vertically and horizontally */
        div[data-testid="stAppViewBlockContainer"] {{
            max-width: 480px !important;
            padding: 2rem !important;
            margin: auto !important;
            display: flex !important;
            flex-direction: column !important;
            justify-content: center !important;
            min-height: 85vh !important;
        }}
        
        /* Hide sidebar when not logged in */
        section[data-testid="stSidebar"] {{
            display: none !important;
        }}
    </style>
    """, unsafe_allow_html=True)

    with st.container(border=True):
        if st.session_state.auth_action == "login":
            st.markdown('<h1 class="auth-title">AI Legal Assistant</h1>', unsafe_allow_html=True)
            st.markdown('<p class="auth-subtitle">AI-Powered Legal Research and Analysis</p>', unsafe_allow_html=True)
            
            email = st.text_input("Email Address", key="login_email")
            password = st.text_input("Password", type="password", key="login_password")
            
            if st.button("Access Dashboard", use_container_width=True, type="primary"):
                if not email or not password:
                    st.error("Please enter both email and password.")
                else:
                    with st.spinner("Authenticating..."):
                        res = api.login(email, password)
                        if res["success"]:
                            st.session_state.token = res["data"]["access_token"]
                            st.session_state.user = res["data"]["user"]
                            st.query_params["token"] = res["data"]["access_token"]
                            st.query_params["username"] = res["data"]["user"]["username"]
                            st.query_params["email"] = res["data"]["user"]["email"]
                            st.success(f"Welcome back, {res['data']['user']['username']}!")
                            time.sleep(0.5)
                            st.rerun()
                        else:
                            st.error(res.get("error", "Invalid credentials"))
            
            st.markdown(f"<p style='text-align: center; margin-top: 15px; margin-bottom: 5px; font-size: 0.85rem; color: {text_secondary};'>Don't have an account?</p>", unsafe_allow_html=True)
            if st.button("Create an account", key="go_to_signup", use_container_width=True, type="secondary"):
                st.session_state.auth_action = "signup"
                st.rerun()
            
        else:
            st.markdown('<h1 class="auth-title">Register Account</h1>', unsafe_allow_html=True)
            st.markdown('<p class="auth-subtitle">Get started with RAG Legal Intelligence</p>', unsafe_allow_html=True)
            
            new_username = st.text_input("Username", key="reg_username")
            new_email = st.text_input("Email Address", key="reg_email")
            new_password = st.text_input("Secure Password", type="password", key="reg_password")
            
            if st.button("Register & Login", use_container_width=True, type="primary"):
                if not new_username or not new_email or not new_password:
                    st.error("Please fill in all fields.")
                elif len(new_username) < 3:
                    st.error("Username must be at least 3 characters.")
                elif "@" not in new_email:
                    st.error("Please enter a valid email address.")
                elif len(new_password) < 8:
                    st.error("Password must be at least 8 characters.")
                else:
                    with st.spinner("Creating profile..."):
                        res = api.signup(new_username, new_email, new_password)
                        if res["success"]:
                            st.success("Account created successfully!")
                            # Automatically log in the user
                            login_res = api.login(new_email, new_password)
                            if login_res["success"]:
                                st.session_state.token = login_res["data"]["access_token"]
                                st.session_state.user = login_res["data"]["user"]
                                st.query_params["token"] = login_res["data"]["access_token"]
                                st.query_params["username"] = login_res["data"]["user"]["username"]
                                st.query_params["email"] = login_res["data"]["user"]["email"]
                                st.session_state.auth_action = "login"
                                time.sleep(0.5)
                                st.rerun()
                            else:
                                st.info("Account created. Please log in.")
                                st.session_state.auth_action = "login"
                                st.rerun()
                        else:
                            st.error(res.get("error", "Registration failed"))
                            
            st.markdown(f"<p style='text-align: center; margin-top: 15px; margin-bottom: 5px; font-size: 0.85rem; color: {text_secondary};'>Already have an account?</p>", unsafe_allow_html=True)
            if st.button("Back to login", key="go_to_login", use_container_width=True, type="secondary"):
                st.session_state.auth_action = "login"
                st.rerun()

# ----------------- MAIN APP DASHBOARD -----------------
else:
    # Fetch conversations if empty or refresh
    conversations_res = api.get_conversations(st.session_state.token)
    if conversations_res["success"]:
        st.session_state.conversations = conversations_res["data"]
    elif conversations_res.get("unauthorized"):
        logout()
        
    # --- SIDEBAR ---
    with st.sidebar:
        st.markdown("<h2>Suits</h2>", unsafe_allow_html=True)
        st.markdown("<p style='font-size:0.8rem; margin-bottom: 20px;'>AI Legal Document Assistant</p>", unsafe_allow_html=True)
        
        st.markdown("<div style='margin-bottom: 20px;'></div>", unsafe_allow_html=True)
        
        # User details Card
        st.markdown(f"""
        <div class='user-card'>
            <div style='font-size:0.75rem; color:{text_muted};'>LOGGED IN AS</div>
            <div style='font-weight:600; font-size:0.95rem; color:{text_primary};'>{st.session_state.user['username']}</div>
            <div style='font-size:0.8rem; color:{text_secondary};'>{st.session_state.user['email']}</div>
        </div>
        """, unsafe_allow_html=True)
        
        if st.button("Logout", key="logout_btn", use_container_width=True):
            logout()
            
        st.markdown("<div class='divider'></div>", unsafe_allow_html=True)
        
        # Create new conversation section
        st.markdown("### New Conversation")
        new_chat_title = st.text_input("Title", placeholder="e.g. NDA Analysis", label_visibility="collapsed", key="new_chat_input")
        if st.button("+ Create Conversation", use_container_width=True):
            if not new_chat_title.strip():
                new_chat_title = f"Chat {len(st.session_state.conversations) + 1}"
            
            res = api.create_conversation(st.session_state.token, new_chat_title)
            if res["success"]:
                st.session_state.current_conversation_id = res["data"]["id"]
                st.session_state.chat_messages = []
                st.session_state.sources_for_last_answer = None
                st.rerun()
            else:
                st.error("Failed to create conversation")
                
        st.markdown("<div class='divider'></div>", unsafe_allow_html=True)
        
        # Conversations List
        st.markdown("### Conversations")
        if not st.session_state.conversations:
            st.markdown(f"<p style='color:{text_muted}; font-style:italic; font-size:0.85rem;'>No conversations yet.</p>", unsafe_allow_html=True)
        else:
            for conv in st.session_state.conversations:
                # Highlight active conversation
                is_active = str(conv["id"]) == str(st.session_state.current_conversation_id)
                if is_active:
                    btn_label = f"• {conv['title']}"
                else:
                    btn_label = f"  {conv['title']}"
                
                # Clicking set active
                if st.button(btn_label, key=f"conv_{conv['id']}", use_container_width=True):
                    st.session_state.current_conversation_id = conv["id"]
                    # Fetch history
                    hist_res = api.get_conversation_history(st.session_state.token, conv["id"])
                    if hist_res["success"]:
                        st.session_state.chat_messages = hist_res["data"]["messages"]
                        st.session_state.sources_for_last_answer = None
                    st.rerun()
                    
        # Rename Active Conversation Section
        if st.session_state.current_conversation_id:
            st.markdown("<div class='divider'></div>", unsafe_allow_html=True)
            st.markdown("### Rename Active Chat")
            current_title = ""
            for conv in st.session_state.conversations:
                if str(conv["id"]) == str(st.session_state.current_conversation_id):
                    current_title = conv["title"]
                    break
            
            rename_title = st.text_input(
                "New Title", 
                value=current_title, 
                key=f"rename_chat_input_{st.session_state.current_conversation_id}",
                label_visibility="collapsed"
            )
            if st.button("Rename", key="rename_chat_btn", use_container_width=True, type="secondary"):
                if rename_title.strip() and rename_title.strip() != current_title:
                    res = api.update_conversation(st.session_state.token, st.session_state.current_conversation_id, rename_title.strip())
                    if res["success"]:
                        st.success("Chat renamed!")
                        time.sleep(0.5)
                        st.rerun()
                    else:
                        st.error("Failed to rename chat")

    # --- MAIN SCREEN ---
    if not st.session_state.current_conversation_id:
        st.markdown(f"""
        <div style='text-align: center; margin-top: 15vh; max-width: 600px; margin-left: auto; margin-right: auto;'>
            <h1 style='color: {primary_color}; font-size: 3.5rem; margin-bottom: 10px; font-weight: 700; letter-spacing: -0.05em;'>Suits</h1>
            <p style='font-size: 1.2rem; color: {text_secondary}; line-height: 1.6;'>
                Welcome to your professional legal document assistant. Suits integrates advanced semantic search (RAG) and generative AI to read and answer complex questions from legal agreements, policies, and files.
            </p>
            <div style='margin-top: 30px; padding: 24px; background-color: {bg_card}; border: 1px solid {border_color}; border-radius: 12px; text-align: left; box-shadow: {shadow};'>
                <h4 style='color: {text_primary}; margin-top:0; font-weight: 600;'>To get started:</h4>
                <ol style='color: {text_secondary}; margin-bottom:0; line-height: 1.6;'>
                    <li>Create a new conversation or select an existing one in the sidebar.</li>
                    <li>Upload your PDF or DOCX legal documents.</li>
                    <li>Ask the assistant questions regarding terms, clauses, or liabilities.</li>
                </ol>
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        # Get active conversation title
        active_title = "Active Chat"
        for conv in st.session_state.conversations:
            if str(conv["id"]) == str(st.session_state.current_conversation_id):
                active_title = conv["title"]
                break
                
        # Header
        st.markdown(f"""
        <div class="chat-header">
            <h2 style="margin: 0; color: {text_primary};">{active_title}</h2>
            <p style="margin: 0; font-size: 0.85rem; color: {text_muted};">ID: {st.session_state.current_conversation_id}</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Split layout into Chat and Document Upload/Details side-by-side or stacked.
        chat_col, doc_col = st.columns([7, 3])
        
        # --- DOCUMENT UPLOAD PANEL (RIGHT COL) ---
        with doc_col:
            st.markdown("### Document Vault")
            st.markdown(f"<p style='font-size:0.85rem; color:{text_secondary};'>Upload new agreements or policies to search over. Supported: PDF, DOCX</p>", unsafe_allow_html=True)
            
            uploaded_file = st.file_uploader(
                "Select File", 
                type=["pdf", "docx"], 
                label_visibility="collapsed",
                key=f"file_uploader_{st.session_state.current_conversation_id}_{st.session_state.uploader_version}"
            )
            
            if uploaded_file is not None:
                upload_key = f"uploaded_{st.session_state.current_conversation_id}_{uploaded_file.name}"
                if upload_key not in st.session_state:
                    with st.spinner("Uploading and processing document..."):
                        file_bytes = uploaded_file.read()
                        upload_res = api.upload_document(
                            token=st.session_state.token,
                            conversation_id=st.session_state.current_conversation_id,
                            title=uploaded_file.name,
                            file_name=uploaded_file.name,
                            file_bytes=file_bytes
                        )
                        if upload_res["success"]:
                            st.session_state[upload_key] = True
                            st.uploader_version = st.session_state.get("uploader_version", 0) + 1
                            st.session_state.uploader_version = st.uploader_version
                            st.success("File uploaded successfully!")
                            time.sleep(1)
                            st.rerun()
                        else:
                            st.error(upload_res.get("error", "Upload failed"))
            
            st.markdown("<div class='divider'></div>", unsafe_allow_html=True)
            
            st.markdown("### Guidelines & Usage")
            st.markdown(f"""
            <div style='font-size:0.85rem; color:{text_secondary}; line-height:1.6;'>
                <ul style='padding-left: 20px; margin: 0;'>
                    <li><b>RAG Context</b>: Every query retrieves the most relevant segments across your uploaded documents.</li>
                    <li><b>Context Window</b>: Model responds based on history + retrieved text.</li>
                    <li><b>Supported Formats</b>: Standard PDFs and MS Word documents.</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)
            
        # --- CHAT CONVERSATION PANEL (LEFT COL) ---
        with chat_col:
            # Refresh history from API to make sure we show correct messages
            history_res = api.get_conversation_history(st.session_state.token, st.session_state.current_conversation_id)
            if history_res["success"]:
                st.session_state.chat_messages = history_res["data"]["messages"]
            
            # Message history container
            chat_container = st.container()
            with chat_container:
                if not st.session_state.chat_messages:
                    st.markdown(f"""
                    <div style='text-align: center; padding: 40px; color: {text_muted}; font-style: italic;'>
                        Start the conversation by asking a question, or upload a legal document.
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    for msg in st.session_state.chat_messages:
                        role = msg["role"]
                        content = msg["content"]
                        
                        if role == "user":
                            with st.chat_message("user"):
                                st.write(content)
                        else:
                            with st.chat_message("assistant"):
                                st.write(content)
                                
                    # If there are RAG sources for the very last generated message, show them
                    if st.session_state.sources_for_last_answer:
                        with st.expander("Citations & Sources Used", expanded=False):
                            for src in st.session_state.sources_for_last_answer:
                                st.markdown(f"- `{src}`")
            
            # Chat input text box
            user_input = st.chat_input("Ask a question about your documents...", key="chat_input")
            if user_input:
                # Add user message to state immediately for responsiveness
                with chat_container:
                    with st.chat_message("user"):
                        st.write(user_input)
                
                # Fetch answer from backend API using streaming
                with st.chat_message("assistant"):
                    message_placeholder = st.empty()
                    
                    # Show loader before the streaming response starts
                    with st.spinner("Thinking..."):
                        stream = api.ask_question_stream(
                            st.session_state.token,
                            st.session_state.current_conversation_id,
                            user_input
                        )
                        stream_iterator = iter(stream)
                        try:
                            first_event = next(stream_iterator)
                        except StopIteration:
                            first_event = None
                    
                    full_answer = ""
                    sources = []
                    
                    if first_event:
                        if not first_event["success"]:
                            st.error(first_event.get("error", "Error requesting streaming response"))
                        else:
                            try:
                                import json
                                chunk_data = json.loads(first_event["data"])
                                if "sources" in chunk_data:
                                    sources = chunk_data["sources"]
                                elif "text" in chunk_data:
                                    full_answer += chunk_data["text"]
                                    message_placeholder.markdown(full_answer + "▌")
                            except Exception:
                                pass
                        
                        for event in stream_iterator:
                            if not event["success"]:
                                st.error(event.get("error", "Error requesting streaming response"))
                                break
                            
                            try:
                                chunk_data = json.loads(event["data"])
                                if "sources" in chunk_data:
                                    sources = chunk_data["sources"]
                                elif "text" in chunk_data:
                                    full_answer += chunk_data["text"]
                                    message_placeholder.markdown(full_answer + "▌")
                            except Exception:
                                pass
                    
                    message_placeholder.markdown(full_answer)
                    
                    if sources:
                        st.session_state.sources_for_last_answer = sources
                        with st.expander("Citations & Sources Used", expanded=False):
                            for src in sources:
                                st.markdown(f"- `{src}`")
                    else:
                        st.session_state.sources_for_last_answer = None
                    
                    st.rerun()
