from configs import KIMI_API, KIMI_BASE_URL, MODEL_NAME_KIMI, TEMPERATURE_KIMI, SYSTEM_PROMPT_KIMI_PERSON
import json
from openai.types.chat.chat_completion import Choice
 
from openai import OpenAI
 
client = OpenAI(
    base_url = KIMI_BASE_URL,
    api_key = KIMI_API
)

def search_impl(query):
    return {
        "query": query,
        "recency_days": 365,
        "domains": []
    }

def chat(messages):
    completion = client.chat.completions.create(
        model= MODEL_NAME_KIMI,
        messages=messages,
        temperature=TEMPERATURE_KIMI,
        tools=[
            {
                "type": "builtin_function",  
                "function": {
                    "name": "$web_search",
                },
            }
        ]
    )
    return completion.choices[0]

def person_info(user_query: str):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT_KIMI_PERSON},
    ]

    # Initial question
    messages.append({
        "role": "user",
        "content": user_query
    })

    finish_reason = None
    while finish_reason is None or finish_reason == "tool_calls":
        choice = chat(messages)
        finish_reason = choice.finish_reason
        if finish_reason == "tool_calls":  # <-- Check if the current response contains tool_calls
            messages.append(choice.message)  # <-- We add the assistant message returned by the Kimi large language model to the context so that the Kimi large language model can understand our request next time
            for tool_call in choice.message.tool_calls:  # <-- There may be multiple tool_calls, so we use a loop to execute each one
                tool_call_name = tool_call.function.name
                tool_call_arguments = json.loads(tool_call.function.arguments)  # <-- The arguments are a serialized JSON Object, so we need to use json.loads to deserialize it
                if tool_call_name == "$web_search":
                    tool_result = search_impl(tool_call_arguments)
                else:
                    tool_result = f"Error: unable to find tool by name '{tool_call_name}'"
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "name": tool_call_name,
                    "content": json.dumps(tool_result),  # <-- We agree to submit the result of the tool call to the Kimi large language model in string format, so we use json.dumps to serialize the execution result into a string here
                })
 
    content = choice.message.content if choice and choice.message and choice.message.content else "[]"

    if not content or not content.strip():
        return "[]"

    # Ensure JSON string
    try:
        json.loads(content)
        return content
    except json.JSONDecodeError:
        return json.dumps([])