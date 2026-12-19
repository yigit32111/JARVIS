from pathlib import Path
from uuid import uuid4

from jarvis.api import create_app
from jarvis.config import Settings

app = create_app(Settings(home=Path("../.cache") / uuid4().hex, key=""))
