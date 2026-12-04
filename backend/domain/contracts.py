from typing import Annotated, Literal
from pydantic import BaseModel,Field,StringConstraints,model_validator

Code=Annotated[str,StringConstraints(pattern=r"^[A-Z0-9-]{3,25}$")]
Minute=Annotated[int,Field(ge=0,le=10080)]
Condition=Literal["damp","loose","dry"]


class Reading(BaseModel):
    state:Condition
    minute:Minute


class Opening(Reading):
    close_minute:Minute

    @model_validator(mode="after")
    def closing_follows_opening(self):
        if self.close_minute<self.minute:
            raise ValueError("Closing minute must not precede the opening minute")
        return self


class Filing(BaseModel):
    pocket:Annotated[int,Field(ge=1,le=500)]
    archive_ticket:Code
