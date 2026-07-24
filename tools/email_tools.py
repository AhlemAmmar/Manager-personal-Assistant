from langchain.tools import tool
import smtplib
import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import make_msgid
import ssl

@tool
def send_email(to: str, subject: str, body: str, cc: str = None) -> str:
    """Send an email.
    Args:
        to: Recipient email address (comma-separated for multiple)
        subject: Email subject line
        body: Email body text
        cc: Optional CC recipients (comma-separated)
    """
    print(f"send_email -> to={to}, subject={subject}")

    smtp_server = os.environ['SMTP_SERVER']   
    smtp_port = int(os.environ.get('SMTP_PORT', 587))
    smtp_user = os.environ['SMTP_USER']          
    smtp_password = os.environ['SMTP_PASSWORD']    
  
    msg = MIMEMultipart()
    msg['From'] = smtp_user
    msg['To'] = to
    msg['Subject'] = subject
    msg['Message-ID'] = make_msgid()

    if cc:
        msg['Cc'] = cc

    msg.attach(MIMEText(body, 'plain'))

    recipients = [addr.strip() for addr in to.split(',')]
    if cc:
        recipients += [addr.strip() for addr in cc.split(',')]

    try:
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL(smtp_server, smtp_port, context=context) as server:

            server.login(smtp_user, smtp_password)
            server.sendmail(smtp_user, recipients, msg.as_string())
            print("Email Sent")
    except smtplib.SMTPAuthenticationError:

        return "❌ Failed to send email: authentication error. Check SMTP_USER / SMTP_PASSWORD."
    except smtplib.SMTPRecipientsRefused:

        return f"❌ Failed to send email: recipient address rejected ({to})."
    except Exception as e:

        return f"❌ Failed to send email: {e}"

    result = f"✅ Email sent to {to}"
    if cc:
        result += f" (cc: {cc})"
    result += f" — subject: '{subject}'"
    print(result)
    return result


import imaplib
import email
import os
from email.header import decode_header
from langchain.tools import tool


def _decode_str(value) -> str:
    """Decode an email header value that may be encoded (e.g. '=?utf-8?...?=')."""
    if not value:
        return ""
    decoded_parts = decode_header(value)
    result = ""
    for part, encoding in decoded_parts:
        if isinstance(part, bytes):
            result += part.decode(encoding or "utf-8", errors="replace")
        else:
            result += part
    return result


def _get_body(msg) -> str:
    """Extract the plain-text body from an email.message.Message, truncated."""
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            content_disposition = str(part.get("Content-Disposition", ""))
            if content_type == "text/plain" and "attachment" not in content_disposition:
                try:
                    charset = part.get_content_charset() or "utf-8"
                    return part.get_payload(decode=True).decode(charset, errors="replace")
                except Exception:
                    continue
        return "(no plain-text body found)"
    else:
        try:
            charset = msg.get_content_charset() or "utf-8"
            return msg.get_payload(decode=True).decode(charset, errors="replace")
        except Exception:
            return "(could not decode body)"


@tool
def read_emails(folder: str = "INBOX", limit: int = 10, unread_only: bool = False) -> str:
    """Read recent emails from a mailbox folder.
    Args:
        folder: Mailbox folder to read from (default 'INBOX')
        limit: Max number of most recent emails to return (default 10)
        unread_only: If True, only return unread emails (default False)
    """
    print(f"read_emails -> folder={folder}, limit={limit}, unread_only={unread_only}")

    imap_server = os.environ.get('IMAP_SERVER', os.environ.get('SMTP_SERVER', 'ssl0.ovh.net'))
    imap_port = int(os.environ.get('IMAP_PORT', 993))
    imap_user = os.environ['SMTP_USER']
    imap_password = os.environ['SMTP_PASSWORD']

    try:
        mail = imaplib.IMAP4_SSL(imap_server, imap_port)
        mail.login(imap_user, imap_password)
    except imaplib.IMAP4.error as e:
        return f"❌ Failed to log in to mailbox: {e}"
    except Exception as e:
        return f"❌ Failed to connect to IMAP server: {e}"

    try:
        status, _ = mail.select(folder)
        if status != "OK":
            return f"❌ Could not open folder '{folder}'. Check the folder name (e.g. 'INBOX', 'Sent')."

        search_criteria = "UNSEEN" if unread_only else "ALL"
        status, data = mail.search(None, search_criteria)
        if status != "OK":
            return "❌ Failed to search mailbox."

        ids = data[0].split()
        if not ids:
            return f"No {'unread ' if unread_only else ''}emails found in '{folder}'."

        # Take the most recent `limit` emails (IDs are in ascending order)
        recent_ids = ids[-limit:]
        recent_ids.reverse()  # newest first

        output = [f"📬 {'Unread' if unread_only else 'Recent'} emails in '{folder}' ({len(recent_ids)}):\n"]

        for eid in recent_ids:
            status, msg_data = mail.fetch(eid, "(RFC822)")
            if status != "OK":
                continue

            raw_email = msg_data[0][1]
            msg = email.message_from_bytes(raw_email)

            subject = _decode_str(msg.get("Subject", "(no subject)"))
            from_ = _decode_str(msg.get("From", "(unknown sender)"))
            date_ = msg.get("Date", "(unknown date)")
            body = _get_body(msg)
            body_preview = body.strip().replace("\r\n", "\n")[:300]

            output.append(
                f"✉️  From: {from_}\n"
                f"   Date: {date_}\n"
                f"   Subject: {subject}\n"
                f"   Preview: {body_preview}\n"
            )

        mail.logout()
        return "\n".join(output)

    except Exception as e:
        return f"❌ Error reading emails: {e}"


tool
def search_emails_by_recipient(recipient: str, folder: str = "INBOX", limit: int = 10) -> str:
    """Search emails sent to a specific recipient address.
    Args:
        recipient: Email address (or part of it) to search for in the 'To' field
        folder: Mailbox folder to search (default 'INBOX'; use 'Sent' to search sent mail)
        limit: Max number of matching emails to return (default 10)
    """
    print(f"search_emails_by_recipient -> recipient={recipient}, folder={folder}")
 
    imap_server = os.environ.get('IMAP_SERVER', os.environ.get('SMTP_SERVER', 'ssl0.ovh.net'))
    imap_port = int(os.environ.get('IMAP_PORT', 993))
    imap_user = os.environ['SMTP_USER']
    imap_password = os.environ['SMTP_PASSWORD']
 
    try:
        mail = imaplib.IMAP4_SSL(imap_server, imap_port)
        mail.login(imap_user, imap_password)
    except imaplib.IMAP4.error as e:
        return f"❌ Failed to log in to mailbox: {e}"
    except Exception as e:
        return f"❌ Failed to connect to IMAP server: {e}"
 
    try:
        status, _ = mail.select(folder)
        if status != "OK":
            return f"❌ Could not open folder '{folder}'. Check the folder name (e.g. 'INBOX', 'Sent')."
 
        # IMAP TO search matches substrings within the To header, case-insensitive
        status, data = mail.search(None, f'(TO "{recipient}")')
        if status != "OK":
            return "❌ Failed to search mailbox."
 
        ids = data[0].split()
        if not ids:
            return f"No emails found addressed to '{recipient}' in '{folder}'."
 
        recent_ids = ids[-limit:]
        recent_ids.reverse()  # newest first
 
        output = [f"📬 Emails to '{recipient}' in '{folder}' ({len(recent_ids)} of {len(ids)} total matches):\n"]
 
        for eid in recent_ids:
            status, msg_data = mail.fetch(eid, "(RFC822)")
            if status != "OK":
                continue
 
            raw_email = msg_data[0][1]
            msg = email.message_from_bytes(raw_email)
 
            subject = _decode_str(msg.get("Subject", "(no subject)"))
            from_ = _decode_str(msg.get("From", "(unknown sender)"))
            to_ = _decode_str(msg.get("To", "(unknown recipient)"))
            date_ = msg.get("Date", "(unknown date)")
            body = _get_body(msg)
            body_preview = body.strip().replace("\r\n", "\n")[:300]
 
            output.append(
                f"✉️  From: {from_}\n"
                f"   To: {to_}\n"
                f"   Date: {date_}\n"
                f"   Subject: {subject}\n"
                f"   Preview: {body_preview}\n"
            )
 
        mail.logout()
        return "\n".join(output)
 
    except Exception as e:
        return f"❌ Error searching emails: {e}"
    

from enum import Enum

class SearchScope(str, Enum):
    SUBJECT = "subject"
    BODY = "body"
    BOTH = "both"



@tool
def search_emails_by_content(
    query: str,
    search_in: SearchScope = SearchScope.BOTH,
    folder: str = "INBOX",
    limit: int = 10,
) -> str:
    """Search emails by keyword in the subject, body, or both.
    Args:
        query: Keyword or phrase to search for
        search_in: Where to search — 'subject', 'body', or 'both' (default 'both')
        folder: Mailbox folder to search (default 'INBOX')
        limit: Max number of matching emails to return (default 10)
    """
    print(f"search_emails_by_content -> query={query}, search_in={search_in}, folder={folder}")
 
    search_in = search_in.strip().lower()
    if search_in not in ("subject", "body", "both"):
        return "❌ Invalid search_in value. Use 'subject', 'body', or 'both'."
 
    imap_server = os.environ.get('IMAP_SERVER', os.environ.get('SMTP_SERVER', 'ssl0.ovh.net'))
    imap_port = int(os.environ.get('IMAP_PORT', 993))
    imap_user = os.environ['SMTP_USER']
    imap_password = os.environ['SMTP_PASSWORD']
 
    try:
        mail = imaplib.IMAP4_SSL(imap_server, imap_port)
        mail.login(imap_user, imap_password)
    except imaplib.IMAP4.error as e:
        return f"❌ Failed to log in to mailbox: {e}"
    except Exception as e:
        return f"❌ Failed to connect to IMAP server: {e}"
 
    try:
        status, _ = mail.select(folder)
        if status != "OK":
            return f"❌ Could not open folder '{folder}'. Check the folder name (e.g. 'INBOX', 'Sent')."
 
        # Build the IMAP search criteria depending on scope
        if search_in == SearchScope.SUBJECT:
            criteria = f'(SUBJECT "{query}")'
        elif search_in == SearchScope.BODY:
            criteria = f'(BODY "{query}")'
        else:
            criteria = f'(OR (SUBJECT "{query}") (BODY "{query}"))'
    
        status, data = mail.search(None, criteria)
        if status != "OK":
            return "❌ Failed to search mailbox. Check IMAP search syntax support on this server."
 
        ids = data[0].split()
        if not ids:
            return f"No emails found matching '{query}' in {search_in} within '{folder}'."
 
        recent_ids = ids[-limit:]
        recent_ids.reverse()  # newest first
 
        output = [f"📬 Emails matching '{query}' ({search_in}) in '{folder}' ({len(recent_ids)} of {len(ids)} total matches):\n"]
 
        for eid in recent_ids:
            status, msg_data = mail.fetch(eid, "(RFC822)")
            if status != "OK":
                continue
 
            raw_email = msg_data[0][1]
            msg = email.message_from_bytes(raw_email)
 
            subject = _decode_str(msg.get("Subject", "(no subject)"))
            from_ = _decode_str(msg.get("From", "(unknown sender)"))
            to_ = _decode_str(msg.get("To", "(unknown recipient)"))
            date_ = msg.get("Date", "(unknown date)")
            body = _get_body(msg)
            body_preview = body.strip().replace("\r\n", "\n")[:300]
 
            output.append(
                f"✉️  From: {from_}\n"
                f"   To: {to_}\n"
                f"   Date: {date_}\n"
                f"   Subject: {subject}\n"
                f"   Preview: {body_preview}\n"
            )
 
        mail.logout()
        return "\n".join(output)
 
    except Exception as e:
        return f"❌ Error searching emails: {e}"