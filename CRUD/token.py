from dataclasses import  dataclass



__schema = "services"
create_otp="""
INSERT INTO services.otp_transaction (token_id, user_id, otp, generate_from, purpose, expire_at)
VALUES (%s,%s,%s,%s,%s, now() + interval '15 minutes');
"""

fetch_otp = """
SELECT 
user_id,
email,
otp_hash,
purpose,
expire_at
from services.otp_transaction_view
WHERE user_id = %s AND email = %s and purpose = %s and token_id = %s;
"""

add_to_token_log = f"""
INSERT INTO {__schema}.token_transaction_log (
token_id,
user_id,
email,
token,
action
)
VALUES (
    %s,
    %s,
    %s,
    %s,
    %s
);
    """
check_valid_token = f"""
SELECT token_id as token_id, action FROM services_views.token_transaction_log_vw
where token_id = %s and action = %s;
"""

mark_as_used = f"""
  UPDATE services.token_transaction_log
   SET is_token_used = true, last_updated_at = now()
  WHERE token_id = %s  ;
"""