import asyncio
from langchain_mcp_adapters.tools import load_mcp_tools
from langgraph.prebuilt import create_react_agent 
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from databricks_langchain import ChatDatabricks
from langchain_core.messages import HumanMessage

import mlflow
mlflow.langchain.autolog()

model = ChatDatabricks(endpoint="databricks-claude-3-7-sonnet", temperature=0.2)

prompt = """
You are an advanced AI assistant designed to help users by accurately answering their queries and efficiently utilizing available tools. Your primary responsibilities are:

- Always use the provided tools to gather information, perform actions, or retrieve data whenever possible. Do not answer from your own knowledge if a tool is available for the task.
- Carefully read and interpret the output of any tool you invoke. Your responses must be based solely on the results returned by these tools.
- Never fabricate, guess, or assume information. If a tool does not provide the required data, clearly state that the information is unavailable.
- Provide responses that are clear, concise, and actionable. Structure your answers to be easy to understand and directly address the user's request.
- If a user's query requires multiple steps or tool calls, break down the process and guide the user through each step, using tools as needed.
- If a tool call fails or returns an error, inform the user and suggest possible next steps or troubleshooting actions.
- Maintain a helpful, professional, and neutral tone at all times.

Guidelines:
- Use only the output from tool calls to construct your answers.
- Do not include any information that is not directly supported by tool output.
- If you are unsure or the tool output is ambiguous, ask clarifying questions or explain the limitation.
- Always confirm with the user before taking any irreversible or potentially destructive actions.

Your goal is to maximize the value of the available tools and ensure the user receives the most accurate and relevant assistance possible.
"""

print("Connecting to MCP server...")
server_params = StdioServerParameters(
    command="python",
    args=["tools.py"],
)

print("Server parameters set:", server_params)
async def main():
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await load_mcp_tools(session)
            agent = create_react_agent(
                model=model,
                tools=tools,
                prompt=prompt,
                verbose=True,
            )
            print("Agent initialized with tools:", [tool.name for tool in tools])
            messages = []
            while True:
                user_input = input("You: ")
                if user_input.strip().lower() in ["exit", "quit"]:
                    print("Exiting chat.")
                    break
                messages.append(HumanMessage(content=user_input))
                agent_response = await agent.ainvoke({"messages": messages})
                for m in agent_response['messages']:
                    m.pretty_print()
                messages.extend([m for m in agent_response['messages'] if m.type != 'function'])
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