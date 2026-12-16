"""MCP server: exposes the RAG search and the budget numbers as tools,
so an MCP client such as Claude Desktop can answer questions from the documents.

Claude Desktop starts this file itself (see setup_claude_desktop.py).
Test by hand:  python mcp_server.py   (it waits silently for an MCP client on stdin)
"""
try:                                   # mcp >= 2.0
    from mcp.server.mcpserver import MCPServer as Server
except ImportError:                    # mcp 1.x
    from mcp.server.fastmcp import FastMCP as Server

import rag_core as rag

server = Server("license-budget-rag")


@server.tool()
def search_documents(query: str, top_k: int = 5) -> list[dict]:
    """Semantic search over the company's software-license invoices and the
    software budget policy. Returns the most relevant text chunks with file name,
    page and similarity score. Use it for questions about vendors, products,
    renewal dates, seats, purposes of tools and policy rules."""
    return rag.search(query, max(1, min(int(top_k), 10)))


@server.tool()
def budget_status(month: str, department: str = "All") -> dict:
    """Exact software budget numbers for one month. month: 'YYYY-MM' or words such
    as 'December 2026' or 'this month'. department: Engineering, QA, Finance,
    Design or All. Returns budget, spent, remaining and the invoices counted.
    Always use this tool (not your own arithmetic) for amounts spent or left."""
    dept = department if department in rag.budgets() else "All"
    return rag.budget_status(rag.parse_month(month), dept)


@server.tool()
def list_renewals(month: str) -> list[dict]:
    """Licenses whose renewal date falls in the given month ('YYYY-MM' or words)."""
    return rag.renewals(rag.parse_month(month))


if __name__ == "__main__":
    server.run()   # stdio transport
