#!/usr/bin/env python3

import os
import pwd

from typing import Optional


class UserIdentityError(RuntimeError):
    """İşletim sistemi kullanıcısı belirlenemediğinde oluşur."""


def get_current_username(
    uid: Optional[int] = None,
) -> str:
    """Gerçek UID üzerinden kullanıcı adını döndürür."""

    selected_uid = os.getuid() if uid is None else uid

    try:
        account = pwd.getpwuid(selected_uid)
    except KeyError as error:
        raise UserIdentityError(
            f"UID için kullanıcı bulunamadı: {selected_uid}"
        ) from error

    username = account.pw_name.strip()

    if not username:
        raise UserIdentityError(
            f"UID {selected_uid} için kullanıcı adı boş."
        )

    return username
