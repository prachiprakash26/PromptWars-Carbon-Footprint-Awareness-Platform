import streamlit as st
import json

st.title("💬 Sustainability Coach Chat")

# Check if user is logged in
if "current_user" not in st.session_state or st.session_state.current_user is None:
    st.warning("Please sign in or enter a username in the sidebar to talk with the coach.")
    st.stop()

user = st.session_state.current_user
db = st.session_state.db
supervisor = st.session_state.supervisor_agent

st.write("Ask your Sustainability Coach anything! Describe your lifestyle to calculate emissions, query what-if reductions, or ask questions about climate terminology.")

# Clear history button
if st.button("🗑️ Clear Chat History"):
    db.clear_chat_history(user["id"])
    st.success("Chat history cleared!")
    st.rerun()

# Display Chat Messages
chat_history = db.get_chat_history(user["id"])

# Container for messages
for chat in chat_history:
    role = chat["role"]
    message = chat["message"]
    
    if role == "user":
        with st.chat_message("user"):
            st.write(message)
    else:
        with st.chat_message("assistant", avatar="🌱"):
            st.write(message)
            
            # Show orchestration details
            agents = chat.get("agents_invoked")
            reasoning = chat.get("reasoning")
            
            if agents:
                st.markdown("**Invoked Agents:**")
                badge_html = "<span class='agent-badge supervisor-badge'>Supervisor Agent</span>"
                for agent in agents:
                    badge_html += f" ➔ <span class='agent-badge'>{agent}</span>"
                st.markdown(badge_html, unsafe_allow_html=True)
                
            if reasoning:
                with st.expander("🔍 Show Routing & Reasoning Path"):
                    st.write(reasoning)

# Chat Input Box
user_input = st.chat_input("Ask: 'What are carbon credits?' or 'I drive 50 km weekly, how can I save 15%?'")

if user_input:
    # Render user message instantly
    with st.chat_message("user"):
        st.write(user_input)
        
    with st.spinner("CarbonMind agents collaborating..."):
        # Process through supervisor
        routing_res = supervisor.process(user["id"], user_input)
        
        # Render assistant response
        with st.chat_message("assistant", avatar="🌱"):
            st.write(routing_res.response_text)
            
            # Show orchestration path
            st.markdown("**Invoked Agents:**")
            badge_html = "<span class='agent-badge supervisor-badge'>Supervisor Agent</span>"
            for agent in routing_res.invoked_agents:
                badge_html += f" ➔ <span class='agent-badge'>{agent}</span>"
            st.markdown(badge_html, unsafe_allow_html=True)
            
            with st.expander("🔍 Show Routing & Reasoning Path"):
                for step in routing_res.reasoning_path:
                    st.write(step)
                    
    # Trigger streamlit rerun to keep chat in order
    st.rerun()
