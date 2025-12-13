import asyncio
import sys
from langchain_mcp_adapters.tools import load_mcp_tools
from langchain.agents import create_agent
from langchain.agents.middleware import (ModelCallLimitMiddleware, ToolRetryMiddleware, TodoListMiddleware, ToolCallLimitMiddleware)
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from databricks_langchain import ChatDatabricks
from langchain_core.messages import HumanMessage
from elevenL import stream_tts
from voice_input import VoiceInput

model = ChatDatabricks(endpoint="databricks-claude-sonnet-4", temperature=0.9)

try:
    with open("main/prompt.md", "r", encoding="utf-8") as f:
        prompt = f.read()
except FileNotFoundError:
    print("prompt.md not found. Falling back to empty prompt.")
    prompt = ""

print("Connecting to MCP server...")
server_params = StdioServerParameters(
    command="python",
    args=["main/tools.py"],
)

async def main():
    use_voice = "--voice" in sys.argv or "-v" in sys.argv

    voice = None
    if use_voice:
        voice = VoiceInput()
        print("\n Voice mode enabled!")
        if not voice.test_microphone():
            print("Microphone test failed. Falling back to text mode.")
            use_voice = False
    else:
        print("\nText mode enabled. Use --voice or -v flag to enable voice input.")
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await load_mcp_tools(session)
            agent = create_agent(
                model=model,
                tools=tools,
                system_prompt=prompt,
                middleware=[
                    ModelCallLimitMiddleware(
                        thread_limit=50,  
                        run_limit=20,     
                        exit_behavior="end",
                    ),
                    ToolCallLimitMiddleware(
                        thread_limit=30,  
                        run_limit=10,     
                    ),
                    ToolRetryMiddleware(
                        max_retries=3,
                        backoff_factor=2.0,
                        initial_delay=1.0,
                    ),
                    TodoListMiddleware(),
                ]
            )
            messages = []
            while True:
                if use_voice and voice:
                    try:
                        user_input = voice.listen()
                        if user_input is None:
                            print("Say 'exit' or 'quit' to end, or just press Enter to skip")
                            continue
                    except KeyboardInterrupt:
                        print("\nSwitching to text mode for this input...")
                        user_input = input("\nYou (text): ")
                else:
                    user_input = input("\nYou: ")
                
                if not user_input or not user_input.strip():
                    continue
                    
                if user_input.strip().lower() in ["exit", "quit", "stop", "bye"]:
                    print("Exiting chat.")
                    break
                messages.append(HumanMessage(content=user_input))
                agent_response = await agent.ainvoke({"messages": messages})
                if agent_response['messages']:
                    last_agent_message = agent_response['messages'][-1]
                    last_agent_message.pretty_print()
                    #stream_tts(last_agent_message.content, )
                    if getattr(last_agent_message, 'type', None) != 'function':
                        messages.append(last_agent_message)
                if agent_response['messages']:
                    last_message = agent_response['messages'][-1]
                    if hasattr(last_message, 'type') and last_message.type == 'function':
                        tool_name = last_message.name
                        tool_args = last_message.parameters
                        tool = next((t for t in tools if t.name == tool_name), None)
                        if tool is None:
                            print(f"Tool {tool_name} not found.")
                            break
                        print(f"Calling tool: {tool_name} with args: {tool_args}")
                        tool_result = await tool.ainvoke(tool_args)
                        messages.append({
                            "type": "function_result",
                            "name": tool_name,
                            "content": tool_result
                        })

if __name__ == "__main__":
    asyncio.run(main())