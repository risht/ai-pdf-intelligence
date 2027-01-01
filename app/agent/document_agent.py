from dataclasses import dataclass
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

INSTRUCTIONS = """Choose one tool for the user's request.

- Use check_invoice only when the user asks to check, validate or read an
  invoice and gives its PDF file name.
- Use search_documents for every other question."""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_documents",
            "description": "Answer a question using the stored documents.",
            "parameters": {
                "type": "object",
                "properties": {"question": {"type": "string"}},
                "required": ["question"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_invoice",
            "description": "Extract one invoice PDF and report problems in it.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_name": {
                        "type": "string",
                        "description": "For example invoice_1.pdf",
                    }
                },
                "required": ["file_name"],
            },
        },
    },
]


class AgentState(TypedDict, total=False):
    question: str
    tool: str
    file_name: str
    answer: str


@dataclass
class AgentAnswer:
    text: str
    tool: str


class DocumentAgent:

    def __init__(self, llm, tools):
        self.llm = llm
        self.tools = tools
        self.graph = self._build_graph()

    def ask(self, question: str) -> AgentAnswer:
        state = self.graph.invoke({"question": question})
        return AgentAnswer(text=state["answer"], tool=state["tool"])

    def _build_graph(self):
        graph = StateGraph(AgentState)

        # Each node is one step
        graph.add_node("choose_tool", self._choose_tool)
        graph.add_node("search_documents", self._search_documents)
        graph.add_node("check_invoice", self._check_invoice)

        # The edges decide which step comes next
        graph.add_edge(START, "choose_tool")
        graph.add_conditional_edges(
            "choose_tool",
            lambda state: state["tool"],
            ["search_documents", "check_invoice"],
        )
        graph.add_edge("search_documents", END)
        graph.add_edge("check_invoice", END)

        return graph.compile()

    def _choose_tool(self, state: AgentState) -> dict:
        name, arguments = self.llm.choose_tool(
            state["question"], INSTRUCTIONS, TOOLS
        )
        file_name = str(arguments.get("file_name") or "").strip()

        if name == "check_invoice" and file_name:
            return {"tool": "check_invoice", "file_name": file_name}

        # No tool, an unknown tool or no file name: search is the safe choice
        return {"tool": "search_documents"}

    def _search_documents(self, state: AgentState) -> dict:
        # Use the user's own words, not the model's version of them
        return {"answer": self.tools.search_documents(state["question"])}

    def _check_invoice(self, state: AgentState) -> dict:
        return {"answer": self.tools.check_invoice(state["file_name"])}