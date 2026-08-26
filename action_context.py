#!/usr/bin/env python3

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class ActionContext:
    """Bir eyleme aktarılabilecek doğrulanmış parametreler."""

    query: Optional[str] = None
    port: Optional[int] = None
