# New User Registration

## 1. Add to Temporary user_details table

* **Table name:** `pending_user_registration`

### Request Body Example

```json
{
  "first_name": "string",
  "last_name": "string",
  "role_type": "user",
  "email": "abc@gmail.com",
  "country_cd": "+91",
  "phone": "7009410569"
}
```

### Response Body Example

```json
{
    "msg": "Check your email for verification link.",
    "code": 201,
    "success": true,
    "error": null,
    "data": {
        "user_id": 12345,
        "email": "abc@gmail.com"
    }
}
```

---

## 2. Set Password and Email Verification

### URL Format

```txt
/auth/verify-email?token=<jwt_token>
```

One link will be sent to the email provided in the first step. On clicking the link, the user will be redirected to a page where they can set their password. The request body for setting the password will be as follows:

### Request Body Example

```json
{
    "new_password": "string",
    "confirm_password": "string"
}
```

### Response Body Example

```json
{
    "msg": "Password set successfully. Your email has been verified.",
    "code": 200,
    "success": true,
    "error": null,
    "data": {
        "user_id": 12345,
        "email": ""
    }
}
```

---

## 3. Final Onboarding and Move to Main user_details Table

After the user has set their password and verified their email, their details will be moved from the `pending_user_registration` table to the main `user_details` table.

The user's status will be updated to `"active"` in the main table, allowing them to log in and access the platform.

User will receive a welcome email confirming their successful registration and providing any necessary onboarding information.

---

# Login User Flow

## 1. User Submits Login Credentials (Email and Password)

User can login by email or phone or userId along with password.

---

### a. Email Login

#### Request Body Example

```json
{
  "credential": {
    "email": "string"
  },
  "password": "string"
}
```

---

### b. Phone Login

#### Request Body Example

```json
{
  "credential": {
    "country_cd": "string",
    "phone": "string"
  },
  "password": "string"
}
```

---

### c. UserId Login

#### Request Body Example

```json
{
  "credential": {
    "user_id": "string"
  },
  "password": "string"
}
```

---

## 2. System Verifies the Credentials Against the `user_details` Table

---

## 3. If Credentials Are Valid

### a. If `is_2fa_enabled` is `true`

System prompts user for 2FA code.

#### Response Body Example

```json
{
    "msg": "2FA code sent to your registered email/phone. Please enter the code to proceed.",
    "code": 200,
    "success": true,
    "error": null,
    "data": {
        "token": "<jwt_token>",
        "is_2fa_required": true
    }
}
```

---

### b. If `is_2fa_enabled` is `false`

System generates JWT token and logs the user in.

#### Response Body Example

```json
{
    "msg": "Login successful.",
    "code": 200,
    "success": true,
    "error": null,
    "data": {
        "token": "<jwt_token>",
        "is_2fa_required": false
    }
}
```

---

## 4. If 2FA is Enabled, User Submits the 2FA Code

### Request Body Example

```json
{
    "token": "<jwt_token>",
    "2fa_code": "123456"
}
```

---

## 5. System Verifies the 2FA Code

### If the 2FA Code is Valid

System generates a new JWT token for the session and logs the user in.

#### Response Body Example

```json
{
    "msg": "Login successful.",
    "code": 200,
    "success": true,
    "error": null,
    "data": {
        "token": "<new_jwt_token>"
    }
}
```

---

### If the 2FA Code is Invalid

System returns an error message.

#### Response Body Example

```json
{
    "msg": "Invalid 2FA code. Please try again.",
    "code": 401,
    "success": false,
    "error": "Unauthorized",
    "data": null
}
```
