# JSONPlaceholder API Test Report

**Executive Verdict:** The system meets the requirements. All test cases passed, including both the "passant" case, which confirmed expected functionality, and the "non-passant" case, which verified correct error handling.

*   **Total Cases:** 2
*   **Passed:** 2
*   **Passant (should pass):** 1/1 passed
*   **Non-Passant (should fail):** 1/1 passed

## Summary

| Case | Type | Category | Verdict |
| --- | --- | --- | --- |
| JPH-API-001 | api | passant | PASS |
| JPH-API-002 | api | non passant | PASS |

---

### JPH-API-001: PASS

**Step 1: Send GET request to https://jsonplaceholder.typicode.com/posts/1**

*   **Request:**
    ```json
    {
      "method": "GET",
      "url": "https://jsonplaceholder.typicode.com/posts/1",
      "headers": {}
    }
    ```
*   **Response:**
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

**Step 2: Assert status code 200 and body contains "title":**

*   **Request:**
    ```json
    {
      "expected_status": 200,
      "body_contains": "\"title\":"
    }
    ```
*   **Response:**
    ```text
    status check passed, body_contains check passed
    ```

---

### JPH-API-002: PASS

**Step 1: Send GET request to /posts/99999**

*   **Request:**
    ```json
    {
      "method": "GET",
      "url": "https://jsonplaceholder.typicode.com/posts/99999",
      "headers": {}
    }
    ```
*   **Response:**
    ```json
    {
      "status_code": 404,
      "body": {}
    }
    ```

---
