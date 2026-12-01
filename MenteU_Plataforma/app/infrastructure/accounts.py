from uuid import uuid4

from app.infrastructure.security import DISABLED_PASSWORD


def retire_demo_accounts(db):
    """Revoke the built-in accounts without breaking appointment and message history."""
    legacy = [
        ('est-demo', 'estudiante@demo.test'),
        *((f'account-p{index}', f'prof{index}@demo.test') for index in range(1, 5)),
    ]
    with db.connect(write=True) as conn:
        for account_id, old_email in legacy:
            db.run(
                conn,
                'UPDATE usuarios SET correo=?, password_hash=? WHERE id=? AND correo=?',
                (f'{uuid4()}@menteu.invalid', DISABLED_PASSWORD, account_id, old_email),
            )
