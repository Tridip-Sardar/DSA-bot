import ast
import os
import re
from collections import defaultdict

import gradio as gr
from dotenv import load_dotenv
from mistralai import Mistral

load_dotenv()
api_key = os.environ.get("MISTRAL_API_KEY")

if not api_key:
    raise ValueError("MISTRAL_API_KEY not found in environment variables")

model = "mistral-small-latest"
client = Mistral(api_key=api_key)

def fibonacci(n):
    if n <= 0:
        return "Please enter a positive integer."
    seq = [0, 1]
    if n == 1:
        return [0]
    for _ in range(2, n):
        seq.append(seq[-1] + seq[-2])
    return {
        "result": seq,
        "time_complexity": "O(n)",
        "space_complexity": "O(1)"
    }

def factorial(n):
    if n < 0:
        return "Factorial is undefined for negative numbers."
    result = 1
    for i in range(1, n + 1):
        result *= i
    return {
        "result": result,
        "time_complexity": "O(n)",
        "space_complexity": "O(1)"
    }

def reverse_sequence(data):
    return {
        "result": data[::-1],
        "time_complexity": "O(n)",
        "space_complexity": "O(n)"
    }

def detect_code_blocks(text):
    return re.findall(r'```(\w+)\n(.*?)```', text, re.DOTALL)

def has_balanced_brackets(code):
    stack = []
    pairs = {'(': ')', '{': '}', '[': ']'}
    for ch in code:
        if ch in pairs:
            stack.append(ch)
        elif ch in pairs.values():
            if not stack or pairs[stack.pop()] != ch:
                return False
    return not stack

def validate_python(code):
    try:
        ast.parse(code)
        return True
    except SyntaxError:
        return False

def has_risky_code(code):
    risky_patterns = [
        r'eval\s*\(',
        r'exec\s*\(',
        r'system\s*\(',
        r'rm\s+-rf',
        r'Runtime\.exec',
        r'ProcessBuilder',
        r'File\.write',
        r'os\.remove'
    ]
    return any(re.search(p, code, re.IGNORECASE) for p in risky_patterns)

def process_query(query):
    query = query.strip().lower()

    if query == "hello":
        return "👋 Hi! Ask me a DSA question."

    if query == "help":
        return "Try: `fibonacci 5`, `reverse [1,2,3]`, or `Explain BFS`"

    if query.startswith("fibonacci"):
        try:
            n = int(query.split()[-1])
            return f"```json\n{fibonacci(n)}\n```"
        except:
            return "Usage: fibonacci <number>"

    if query.startswith("factorial"):
        try:
            n = int(query.split()[-1])
            return f"```json\n{factorial(n)}\n```"
        except:
            return "Usage: factorial <number>"

    if query.startswith("reverse"):
        try:
            data = ast.literal_eval(query.split(" ", 1)[1])
            return f"```json\n{reverse_sequence(data)}\n```"
        except:
            return 'Usage: reverse [1,2,3] OR reverse "hello"'

    response = client.chat.complete(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a DSA expert.\n"
                    "1. Provide code\n"
                    "2. Explain time and space complexity\n"
                    "3. Use Big-O notation\n"
                    "4. Include ASCII visualizations when helpful"
                )
            },
            {"role": "user", "content": query}
        ],
        temperature=0.3
    )

    text = response.choices[0].message.content

    validations = []
    code_blocks = detect_code_blocks(text)

    for lang, code in code_blocks:
        lang = lang.lower()
        issues = []

        if not has_balanced_brackets(code):
            issues.append("Unbalanced brackets")

        if has_risky_code(code):
            issues.append("🚨 Risky operations detected")

        if lang == "python":
            valid = "Valid" if validate_python(code) else "Invalid"
        else:
            valid = "Basic static check"

        validations.append(
            f"**🔍 {lang.upper()} Code Analysis**\n"
            f"- Validation: {valid}\n"
            f"- Issues: {issues or 'None detected'}\n"
        )

    return text + "\n\n" + "\n".join(validations)

with gr.Blocks(title="🧠 DSA Assistant Bot") as demo:
    gr.Markdown("## 🧠 AI-Powered DSA Learning Assistant")
    gr.Markdown(
        "Ask algorithm or data structure questions. "
        "Supports code validation and safety checks."
    )

    query = gr.Textbox(
        label="Ask a DSA Question",
        placeholder="e.g. Explain Dijkstra's algorithm"
    )

    submit_btn = gr.Button("Submit")
    output = gr.Markdown()

    def set_loading():
        return "⏳ Thinking..."

    submit_btn.click(
        fn=set_loading,
        inputs=None,
        outputs=output
    ).then(
        fn=process_query,
        inputs=query,
        outputs=output
    )


    gr.Examples(
        examples=[
            "fibonacci 6",
            "reverse [1,2,3]",
            "Explain BFS algorithm",
            "Difference between stack and queue"
        ],
        inputs=query
    )

demo.launch(share=True)