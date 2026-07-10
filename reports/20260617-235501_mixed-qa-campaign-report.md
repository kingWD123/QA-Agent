# Mixed QA Campaign Report

## Executive Verdict

**The system meets the requirements.** All test cases passed, with a total of 4 successful tests.

*   **Passant cases (should pass):** 2/2 PASSED
*   **Non-passant cases (should be rejected):** 2/2 PASSED

All features behaved as expected: standard operations were successful, and invalid operations were correctly rejected.

## Summary Table

| Case | Type | Category | Verdict |
| --- | --- | --- | --- |
| web_home_page_success | web | passant | PASS |
| web_404_error_page | web | non passant | PASS |
| api_get_post_1_success | api | passant | PASS |
| api_get_post_99999_404 | api | non passant | PASS |

---

### web_home_page_success (PASS)

*   **Step 1: Navigate to the home page.**
    *   **Action:** Navigate to https://books.toscrape.com
    *   **Result:** Page loaded successfully with title 'All products | Books to Scrape - Sandbox'.
    *   **Proof:**
        ![step](reports/screenshots/job_0_web_home_page_success_01_loaded.png)

*   **Step 2: Verify book titles are visible, book prices are visible, and the page title contains 'Books to Scrape'.**
    *   **Action:** Evaluate JavaScript to check for book elements and page title.
    *   **Result:** Book titles visible: true, Book prices visible: true, Page title: 'All products | Books to Scrape - Sandbox', Page title contains 'Books to Scrape': true.
    *   **Proof:**
        ![step](reports/screenshots/job_0_web_home_page_success_02_results.png)

---

### web_404_error_page (PASS)

*   **Step 1: Navigate to a non-existent URL.**
    *   **Action:** Navigate to https://books.toscrape.com/this-page-does-not-exist-404
    *   **Result:** Page loaded with title '404 Not Found'.
    *   **Proof:**
        ![step](reports/screenshots/job_1_web_404_error_page_01_loaded.png)

*   **Step 2: Verify the page displays a 'Not Found' or '404' message.**
    *   **Action:** Evaluate JavaScript to check for 'Not Found' or '404' in page text and title.
    *   **Result:** Page contains 'Not Found': true, Page contains '404': true, Page title: '404 Not Found', Page title contains '404 Not Found': true.
    *   **Proof:**
        ![step](reports/screenshots/job_1_web_404_error_page_02_results.png)

---

### api_get_post_1_success (PASS)

*   **Step 1: Send GET request to /posts/1**
    *   **Action:** Send GET request to /posts/1
    *   **Result:** The API responded correctly.
    *   **Proof:**
        ```json
        {
          "request": {
            "method": "GET",
            "url": "https://jsonplaceholder.typicode.com/posts/1"
          },
          "response": {
            "status_code": 200,
            "body": {
              "userId": 1,
              "id": 1,
              "title": "sunt aut facere repellat provident occaecati excepturi optio reprehenderit"
            }
          }
        }
        ```

*   **Step 2: Assert status code is 200 and body contains 'title'**
    *   **Action:** Assertion against response from step 1.
    *   **Result:** Status check passed, body contains 'title' check passed.
    *   **Proof:** 2/2 checks passed

---

### api_get_post_99999_404 (PASS)

*   **Step 1: Send GET request to /posts/99999.**
    *   **Action:** Send GET request to /posts/99999.
    *   **Result:** The API responded correctly.
    *   **Proof:**
        ```json
        {
          "request": {
            "method": "GET",
            "url": "https://jsonplaceholder.typicode.com/posts/99999"
          },
          "response": {
            "status_code": 404,
            "body": {}
          }
        }
        ```

*   **Step 2: Assert that the status code is 404.**
    *   **Action:** Expected status: 404, Actual status: 404
    *   **Result:** { "passed": true, "message": "Status OK (404)" }
    *   **Proof:** Status OK (404)
