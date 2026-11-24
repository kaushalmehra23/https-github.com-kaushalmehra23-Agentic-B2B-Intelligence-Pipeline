import os
import sys
sys.path.append(os.path.abspath('.'))

from db_scripts.db_connect import SessionLocal
from backend.services.model import Conversation, Message
from backend.user.model import UserModel

def main():
    db = SessionLocal()
    try:
        convs = db.query(Conversation).filter(Conversation.title == None).all()
        for conv in convs:
            first_msg = db.query(Message).filter(
                Message.conversation_id == conv.id,
                Message.role == 'user'
            ).order_by(Message.created_at.asc()).first()
            if first_msg:
                conv.title = first_msg.content
        db.commit()
        print(f"Updated {len(convs)} conversations.")
    except Exception as e:
        print("Error:", e)
    finally:
        db.close()

if __name__ == "__main__":
    main()
