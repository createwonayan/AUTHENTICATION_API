# Authentication API — Endpoint Reference

Base URL: `https://authentication-five-indol.vercel.app`

---

## Response Envelope

Every endpoint (success or error) returns this shape:

```json
{
  "msg": "string",
  "success": true,
  "code": 200,
  "error": null,
  "data": {}
}
```

| Field | Type | Description |
|---|---|---|
| `msg` | string | Human-readable status message |
| `success` | boolean | `true` on success, `false` on error |
| `code` | integer | HTTP status code mirrored in body |
| `error` | string \| null | Error label (e.g. `"Unauthorized"`) — `null` on success |
| `data` | object \| null | Payload — shape varies per endpoint |

---

## Password Rules

All password fields (`new_password`) must satisfy:

- Minimum **8 characters**
- No **spaces**
- At least one **uppercase** letter
- At least one **lowercase** letter
- At least one **digit** (`0–9`)
- At least one **special character** (e.g. `!@#$%^&*`)

---

## Credential Union

Endpoints that accept a `credential` field support **one of** the following shapes:

```json
{ "email": "user@example.com" }
```
```json
{ "country_cd": "+91", "phone": "9876543210" }
```
```json
{ "user_id": "AY12345678" }
```

---

## Endpoints

---

### `GET /`

Health ping.

**Response `200`**
```json
{ "msg": "Hello, I am good! How are you?🐼🐼" }
```

---

### `GET /health`

Service health check.

**Response `200`**
```json
{ "greet": "welcome to authentication" }
```

---

### `POST /v1/auth/signup`

Register a new user. Sends a set-password link to the provided email.

**Headers**
| Key | Value |
|---|---|
| `Content-Type` | `application/json` |

**Request Body**
```json
{
  "first_name": "Ayan",
  "last_name": "Pradhan",
  "email": "ayan@example.com",
  "phone": "9876543210",
  "country_cd": "+91",
  "role_type": "user"
}
```

| Field | Type | Required | Constraints |
|---|---|---|---|
| `first_name` | string | Yes | min length 3 |
| `last_name` | string | Yes | min length 3 |
| `email` | string | Yes | must contain `@` |
| `phone` | string | Yes | exactly 10 digits |
| `country_cd` | string | No | pattern `+XX`, default `+91` |
| `role_type` | string | No | one of `user`, `admin`, `guest`, `other` — default `user` |

**Response `201`**
```json
{
  "msg": "Verification email sent. Please verify your email and set your password.",
  "success": true,
  "code": 201,
  "error": null,
  "data": {
    "email": "ayan@example.com",
    "email_verification_required": true
  }
}
```

**Error Responses**
| Status | `error` | `msg` |
|---|---|---|
| `409` | `"Conflict"` | `"User EmailId or PhoneNo already registered."` |
| `422` | `"Validation Failed"` | Pydantic field errors |
| `500` | `"Server Not Found"` | `"Internal Server Error"` |

---

### `POST /v1/auth/signup/setpassword`

Set password after clicking the sign-up email link. Finalises the user account.

**Headers**
| Key | Value |
|---|---|
| `Content-Type` | `application/json` |

**Cookie**
| Name | Value | Notes |
|---|---|---|
| `Authorization` | `Bearer <signup_jwt_token>` | Token received via the set-password email link |

**Request Body**
```json
{
  "new_password": "MyPass@123",
  "confirm_new_password": "MyPass@123"
}
```

| Field | Type | Required | Constraints |
|---|---|---|---|
| `new_password` | string | Yes | must satisfy password rules |
| `confirm_new_password` | string | Yes | must match `new_password` |

**Response `201`**
```json
{
  "msg": "Password setup successful",
  "success": true,
  "code": 201,
  "error": null,
  "data": {
    "user_id": "AY12345678",
    "email": "ayan@example.com"
  }
}
```

**Error Responses**
| Status | `error` | `msg` |
|---|---|---|
| `401` | `"Unauthorized"` | `"Invalid token"` |
| `401` | `"Unauthorized"` | `"Token expired"` |
| `404` | `"Not Found"` | `"Pending user not found"` |
| `500` | `"Server Not Found"` | `"Internal Server Error"` |

---

### `POST /v1/auth/otp/login`

Login via OTP. Sends a 4-digit OTP to the user's email. For users with 2FA **enabled**, returns a `challenge_token` to use in the verification step. For users with 2FA **disabled**, returns a session token directly.

**Headers**
| Key | Value |
|---|---|
| `Content-Type` | `application/json` |

**Request Body**
```json
{
  "credential": { "email": "ayan@example.com" },
  "password": "MyPass@123"
}
```

| Field | Type | Required | Notes |
|---|---|---|---|
| `credential` | object | Yes | See [Credential Union](#credential-union) |
| `password` | string | Yes | must satisfy password rules |

**Response `200` — 2FA enabled (OTP sent)**
```json
{
  "msg": "OTP send successful",
  "success": true,
  "code": 200,
  "error": null,
  "data": {
    "mode": "otp",
    "challenge_token": "<jwt_token>"
  }
}
```

**Response `200` — 2FA disabled (direct login)**
```json
{
  "msg": "Login Successful",
  "success": true,
  "code": 200,
  "error": null,
  "data": {
    "token": "<session_jwt_token>"
  }
}
```

**Error Responses**
| Status | `error` | `msg` |
|---|---|---|
| `401` | `"Unauthorized"` | `"Invalid login credential"` |
| `404` | `"Not Found"` | `"User Not Found"` |
| `500` | `"Server Not Found"` | `"Internal Server Error"` |

---

### `POST /v1/auth/otp/login/2fa_verify`

Verify the OTP received by email after an OTP login attempt. On success, sets the session token as a cookie.

**Headers**
| Key | Value |
|---|---|
| `Content-Type` | `application/json` |

**Request Body**
```json
{
  "challenge_token": "<jwt_token from otp/login>",
  "otp": "4829"
}
```

| Field | Type | Required | Notes |
|---|---|---|---|
| `challenge_token` | string | Yes | JWT returned from `POST /v1/auth/otp/login` |
| `otp` | string | Yes | 4-digit OTP sent to email |

**Response `200`**

> Sets cookie: `Authorization: Bearer <session_jwt_token>`

```json
{
  "msg": "Login Successful",
  "success": true,
  "code": 200,
  "error": null,
  "data": {
    "token": "<session_jwt_token>"
  }
}
```

**Error Responses**
| Status | `error` | `msg` |
|---|---|---|
| `401` | `"Unauthorized"` | `"Invalid OTP"` |
| `401` | `"Unauthorized"` | `"OTP expired"` |
| `500` | `"Server Not Found"` | `"Internal Server Error"` |

---

### `POST /v1/auth/magic_link/login` *(Deprecated)*

Login via a magic link sent to email. Same request/response shape as `otp/login` with `mode: "magic_link"`. Not actively maintained.

---

### `POST /v1/auth/me`

Get the currently authenticated user's profile.

**Cookie**
| Name | Value | Notes |
|---|---|---|
| `Authorization` | `Bearer <session_jwt_token>` | Session token from login |

**Response `200`**
```json
{
  "msg": "Authenticated",
  "success": true,
  "code": 200,
  "error": null,
  "data": {
    "user_id": "AY12345678",
    "first_name": "Ayan",
    "last_name": "Pradhan",
    "full_name": "Ayan Pradhan",
    "email": "ayan@example.com",
    "phone": "9876543210",
    "country_cd": "+91",
    "role_type": "user",
    "is_active": true,
    "is_2fa_enabled": true
  }
}
```

**Error Responses**
| Status | `error` | `msg` |
|---|---|---|
| `401` | `"Unauthorized"` | `"Invalid token"` |
| `401` | `"Unauthorized"` | `"Token expired"` |
| `404` | `"Not Found"` | `"User Not Found"` |
| `500` | `"Server Not Found"` | `"Internal Server Error"` |

---

### `POST /v1/auth/forgot-password`

Initiate a password reset. Sends a reset link to the user's email.

**Headers**
| Key | Value |
|---|---|
| `Content-Type` | `application/json` |

**Request Body**
```json
{
  "credential": { "email": "ayan@example.com" }
}
```

| Field | Type | Required | Notes |
|---|---|---|---|
| `credential` | object | Yes | See [Credential Union](#credential-union) |

**Response `202`**
```json
{
  "msg": "If an account exists for this email, a password reset link has been sent.",
  "success": true,
  "code": 202,
  "error": null,
  "data": {
    "email": "ayan@example.com"
  }
}
```

**Error Responses**
| Status | `error` | `msg` |
|---|---|---|
| `404` | `"Not Found"` | `"User Not Found"` |
| `500` | `"Server Not Found"` | `"Internal Server Error"` |

---

### `POST /v1/auth/reset-password`

Set a new password using the reset link token.

**Headers**
| Key | Value |
|---|---|
| `Content-Type` | `application/json` |

**Cookie**
| Name | Value | Notes |
|---|---|---|
| `Authorization` | `Bearer <password_reset_jwt_token>` | Token received via the forgot-password email link |

**Request Body**
```json
{
  "new_password": "NewPass@456",
  "confirm_new_password": "NewPass@456"
}
```

| Field | Type | Required | Constraints |
|---|---|---|---|
| `new_password` | string | Yes | must satisfy password rules |
| `confirm_new_password` | string | Yes | must match `new_password` |

**Response `200`**
```json
{
  "msg": "Password Updated",
  "success": true,
  "code": 200,
  "error": null,
  "data": {
    "user_id": "AY12345678",
    "email": "ayan@example.com"
  }
}
```

**Error Responses**
| Status | `error` | `msg` |
|---|---|---|
| `400` | `"Password reset failed"` | `"Password reset failed!"` |
| `401` | `"Unauthorized"` | `"Invalid token"` |
| `401` | `"Unauthorized"` | `"Token expired"` |
| `500` | `"Server Not Found"` | `"Internal Server Error"` |

---

### `DELETE /v1/auth/logout`

Log out the current user by clearing the session cookie.

**Response `200`**

> Deletes cookie: `Authorization`

```json
{
  "msg": "Log Out successful",
  "success": true,
  "code": 202,
  "error": null,
  "data": null
}
```

---

## Web Pages (Browser-facing)

These routes return **HTML pages**, not JSON. They are intended to be opened in a browser via links from emails.

---

### `GET /pages/auth/setpassword`

Renders the set-password HTML form. Called when the user clicks the sign-up email link.

**Query Parameters**
| Param | Type | Required | Notes |
|---|---|---|---|
| `token` | string | Yes | JWT from the sign-up email |

**Response `200`** — HTML page (`set_password.html`)

**Response `401`** — HTML page (`token-expire.html`) if token is invalid or expired

---

### `GET /pages/auth/reset-password`

Renders the reset-password HTML form. Called when the user clicks the forgot-password email link.

**Query Parameters**
| Param | Type | Required | Notes |
|---|---|---|---|
| `token` | string | Yes | JWT from the forgot-password email |

**Response `200`** — HTML page (`reset_password.html`)

**Response `401`** — HTML page (`token-expire.html`) if token is invalid or expired

---

## Token & Cookie Reference

| Token Purpose | Where it appears | Created by | Consumed by |
|---|---|---|---|
| `SIGN_UP` | Cookie `Authorization` | `/signup` (via email link) | `/signup/setpassword` |
| `LOGIN_SESSION` | Cookie `Authorization` | `/otp/login/2fa_verify` or direct login | `/me`, `/reset-password` |
| `LOGIN_2FA_OTP` | Body `challenge_token` | `/otp/login` | `/otp/login/2fa_verify` |
| `PASSWORD_RESET` | Cookie `Authorization` | `/forgot-password` (via email link) | `/reset-password` |

All tokens are JWTs signed with `HS256` and expire based on env config (`JWTTOKENEXPIRATIONMINUTES`, default 30 min). Tokens are single-use — they are marked as used in the DB after consumption.
