from typing import Annotated
from pydantic import Field
from mcp_server import MCPToolset
from core.mcp_security import require_coach
from .models import TrainingSession
from .mcp_schemas import SessionItemInput
from .mcp_services import create_training_session, serialize_session


class SessionTools(MCPToolset):
    def create_session(
        self,
        title: Annotated[str, Field(min_length=1, max_length=200)],
        items: Annotated[list[SessionItemInput], Field(min_length=1, max_length=50)],
        goal: str = '',
        notes: str = '',
    ) -> dict:
        '''Create and save a complete training template (not a calendar event). Call only after the user has requested saving the plan. Use real exercise IDs from search_exercises. For exercise items, omitted duration uses the catalog default; free blocks require title and duration. List order is training order. Do not automatically retry a write after a timeout.'''
        user = require_coach(self.request)
        session = create_training_session(user=user, title=title, items=items,
                                          goal=goal, notes=notes)
        return serialize_session(session, self.request)

    def get_session(self, session_id: int) -> dict:
        '''Read an active training template and its ordered items by session ID.'''
        require_coach(self.request)
        session = TrainingSession.objects.filter(pk=session_id, archived=False).first()
        if session is None:
            raise ValueError('Active training session not found.')
        return serialize_session(session, self.request)
