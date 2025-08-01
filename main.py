from langchain_core.prompts import ChatPromptTemplate
from langchain_community.chat_models import ChatOllama
from langchain_core.runnables import RunnableConfig
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_core.chat_history import InMemoryChatMessageHistory

#llm = ChatOllama(model="llama3.1:8b")
llm = ChatOllama(model="gemma3:1b")

prompt = ChatPromptTemplate.from_template(
    """
    You are a helpful assistant named {name}. Here is the conversation so far:
    {chat_history}
    
    User: {input}
    AI:"""
    )

# Create a memory to store the conversation history
chain = prompt | llm
store = {}
def get_history(session_id: str):
    if session_id not in store:
        store[session_id] = InMemoryChatMessageHistory()
    return store[session_id]
chain_with_history = RunnableWithMessageHistory(
    chain,
    get_session_history=get_history,
    input_messages_key="input",
    history_messages_key="chat_history"
)

# Simple CLI loop to run the agent
def main():
    print("💬 Agent is ready. Type 'exit' to quit.")
    session_id = "chat-session"
    prompt_count = 0
    while True:
        user_input = input("You: ")
        if user_input.lower() in ['exit', 'quit']:
            break
        response = chain_with_history.invoke({"input": user_input, "name": "Nayan"}, config=RunnableConfig(configurable={"session_id": session_id}))
        print("AI:", response.content)

        # Clearing memory after every 3 prompts
        prompt_count += 1
        if prompt_count == 3:
            if session_id in store:
                store[session_id] = InMemoryChatMessageHistory()
            print("[Memory has been cleared after 3 prompts.]")
            prompt_count = 0

if __name__ == "__main__":
    main()