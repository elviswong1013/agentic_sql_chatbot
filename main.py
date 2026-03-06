"""Main entry point for the Agentic SQL Chatbot."""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import create_sample_database, DatabaseManager
from agent.graph import SQLAgent
from agent.state import AgentState
from utils.formatter import (
    format_welcome,
    format_user_message,
    format_assistant_message,
    format_error,
    format_sql_execution,
)
from utils.validator import format_confirmation_message
from config import colorize, bold, READ_ONLY_MODE, OPENAI_API_KEY
import readline  # For better input handling


class ChatInterface:
    """Command-line chat interface for the SQL agent."""

    def __init__(self):
        """Initialize the chat interface."""
        # Check for API key
        if not OPENAI_API_KEY or OPENAI_API_KEY == "your_openai_api_key_here":
            print(colorize("⚠️  ERROR: OpenAI API key not configured!", "error"))
            print(colorize("Please set your OPENAI_API_KEY in the .env file.", "text"))
            print(colorize("Get your API key from: https://platform.openai.com/api-keys", "accent"))
            sys.exit(1)

        # Initialize database
        print(colorize("📦 Loading database...", "accent"))
        self.db = create_sample_database()
        print(colorize("✓ Database loaded successfully!\n", "assistant"))

        # Initialize agent
        print(colorize("🤖 Initializing agent...", "accent"))
        self.agent = SQLAgent(self.db)
        print(colorize("✓ Agent ready!\n", "assistant"))

        # Pending confirmation state
        self.pending_confirmation = None
        self.last_sql = None

    def display_result(self, state: AgentState):
        """Display the agent's response.

        Args:
            state: Agent state with results
        """
        # Check for errors
        if state.get("error"):
            if state["error"] == "Waiting for user confirmation":
                # Show confirmation prompt
                print(format_confirmation_message(self.last_sql))
                return
            print(format_error(state["error"]))
            return

        # Display results
        result = state.get("query_result")
        if result:
            formatted = result.get("formatted")
            if formatted:
                if result.get("type") in ("schema", "help"):
                    print(f"\n{formatted}")
                else:
                    print(f"\n{formatted}")

        # Show SQL if generated
        sql = state.get("generated_sql")
        if sql and not result.get("formatted"):
            print(format_sql_execution(sql))

    def handle_input(self, user_input: str) -> bool:
        """Handle user input.

        Args:
            user_input: User's message

        Returns:
            False to continue, True to exit
        """
        user_input = user_input.strip()

        # Handle commands
        if user_input.lower() in ("exit", "quit", "q"):
            print(colorize("\n👋 Goodbye!", "assistant"))
            return True

        if user_input.lower() == "clear":
            os.system("cls" if os.name == "nt" else "clear")
            print(format_welcome())
            return False

        if user_input.lower() == "schema":
            print(f"\n{self.agent.get_schema_info()}")
            return False

        # Handle pending confirmation
        if self.pending_confirmation:
            if user_input.lower() in ("yes", "y"):
                # Process with confirmation
                state = self.agent.process_query(self.pending_confirmation, confirmed=True)
                self.display_result(state)
            else:
                print(colorize("❌ Query cancelled.", "error"))

            self.pending_confirmation = None
            self.last_sql = None
            return False

        # Process query
        state = self.agent.process_query(user_input)

        # Check if confirmation is needed
        if state.get("needs_confirmation"):
            self.pending_confirmation = user_input
            self.last_sql = state.get("generated_sql")
            print(format_confirmation_message(self.last_sql))
            return False

        # Display result
        self.display_result(state)

        return False

    def run(self):
        """Run the chat interface."""
        print(format_welcome())

        # Main loop
        while True:
            try:
                user_input = input(f"\n{colorize('👤 You: ', 'user')}")

                if not user_input.strip():
                    continue

                print()  # Empty line for spacing

                should_exit = self.handle_input(user_input)

                if should_exit:
                    break

            except KeyboardInterrupt:
                print(colorize("\n\n👋 Goodbye!", "assistant"))
                break
            except EOFError:
                break


def main():
    """Main entry point."""
    try:
        chat = ChatInterface()
        chat.run()
    except Exception as e:
        print(colorize(f"\n❌ Fatal error: {str(e)}", "error"))
        sys.exit(1)


if __name__ == "__main__":
    main()
