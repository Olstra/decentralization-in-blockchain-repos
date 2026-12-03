from pydantic import BaseModel


class PullRequestReview(BaseModel):
    user_id: int
    user_login: str
