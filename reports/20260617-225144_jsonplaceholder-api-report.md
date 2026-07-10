# JSONPlaceholder API Test Report

**Executive Verdict:** The system meets the requirements.
- **Passant cases:** 1/1 passed.
- **Non-passant cases:** 1/1 passed.

## Summary

| Case | Type | Category | Verdict |
| --- | --- | --- | --- |
| `get-post-1-passant` | api | passant | PASS |
| `get-post-99999-non-passant` | api | non passant | PASS |

---

## `get-post-1-passant` [PASS]

**Step 1:** Send GET request to /posts/1

**Request:**
```json
{
  "method": "GET",
  "url": "https://jsonplaceholder.typicode.com/posts/1"
}
```

**Response:**
```json
{
  "status_code": 200,
  "body": {
    "userId": 1,
    "id": 1,
    "title": "sunt aut facere repellat provident occaecati excepturi optio reprehenderit",
    "body": "quia et suscipit\nsuscipit recusandae consequuntur expedita et cum\nreprehenderit molestiae ut ut quas totam\nnostrum rerum est autem sunt rem eveniet architecto"
  }
}
```

**Proof:** Status Code: 200, Body contains: "title":"sunt aut facere repellat provident occaecati excepturi optio reprehenderit"

---

## `get-post-99999-non-passant` [PASS]

**Step 1:** Send GET request to https://jsonplaceholder.typicode.com/posts/99999

**Request:**
```json
{
  "method": "GET",
  "url": "https://jsonplaceholder.typicode.com/posts/99999"
}
```

**Response:**
```json
{
  "status_code": 404,
  "body": {}
}
```

**Proof:** Status code: 404, Body: {}
