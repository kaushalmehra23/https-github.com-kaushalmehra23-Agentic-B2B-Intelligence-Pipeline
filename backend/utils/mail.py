from ast import Dict
from fastapi import HTTPException, status
from fastapi_mail import FastMail, MessageSchema, ConnectionConfig, MessageType
from pydantic import EmailStr
from typing import List
import os
from dotenv import load_dotenv

from agentic.agents.action_planner import AnyAction
load_dotenv()

conf = ConnectionConfig(
    MAIL_USERNAME = "chickenbanana2789@gmail.com",
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD"),
    MAIL_FROM = "chickenbanana2789@gmail.com",
    MAIL_PORT = 587,
    MAIL_SERVER = "smtp.gmail.com",
    MAIL_FROM_NAME="Learn-FastAPI",
    MAIL_STARTTLS = True,
    MAIL_SSL_TLS = False,
    USE_CREDENTIALS = True,
    VALIDATE_CERTS = True
)


async def send_conf_email(emails: List[EmailStr]) -> Dict:
    html = """<p>Hi, this is to notify that you have registered into the ClientIQ</p> """

    message = MessageSchema(
        subject="Learn-FastAPI",
        recipients=emails,
        body=html,
        subtype=MessageType.html)

    fm = FastMail(conf)
    await fm.send_message(message)
    return {"message": "email has been sent"}


async def send_email(email_data: AnyAction) -> None:
    mail_body = email_data.get("body")
    # mail_recipients = email_data.get("to_email")
    mail_recipients = ["kaushalm23@iitk.ac.in"]
    mail_subject = email_data.get("subject")

    message = MessageSchema(
        subject=mail_subject,
        recipients=mail_recipients,
        body=mail_body,
        subtype=MessageType.plain)

    fm = FastMail(conf)
    try:
        await fm.send_message(message)
    except Exception as e:
        raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Email can't be sent!"
                )
