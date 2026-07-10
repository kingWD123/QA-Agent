# JSONPlaceholder API QA Report

**Executive Verdict:** The system meets the requirements. All test cases passed, including the non-passant case which was correctly rejected.

*   **Passant cases:** 1/1 passed
*   **Non-passant cases:** 1/1 passed
*   **Total:** 2/2 passed

## Summary

| Case | Type | Category | Verdict |
| --- | --- | --- | --- |
| get_post_1_passant | api | passant | PASS |
| get_post_99999_non_passant | api | non passant | PASS |

---

## get_post_1_passant: PASS

**Step 1:** Send GET request to https://jsonplaceholder.typicode.com/posts/1

*   **Request:**
    ```json
    {
      "method": "GET",
      "url": "https://jsonplaceholder.typicode.com/posts/1"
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

**Step 2:** Assert response status code is 200 and body contains 'title'

*   **Request:**
    ```
    Assertion against the response from step 1
    ```
*   **Response:**
    ```json
    {
      "passed": true,
      "summary": "2/2 checks passed",
      "checks": [
        {
          "name": "status",
          "passed": true,
          "message": "expected 200, got 200"
        },
        {
          "name": "body_contains",
          "passed": true,
          "message": "'title' found"
        }
      ]
    }
    ```

---

## get_post_99999_non_passant: PASS

**Step 1:** Send GET request to /posts/99999

*   **Request:**
    ```json
    {
      "method": "GET",
      "url": "https://jsonplaceholder.typicode.com/posts/99999"
    }
    ```
*   **Response:**
    ```json
    {
      "status_code": 404,
      "body": {}
    }
    ```
