# QA Report: Mixed Web & API Campaign

**Executive Verdict: Partial Pass (3/4)**

The system partially meets the requirements. While all non-passant (negative) test cases passed, demonstrating correct error handling, one of the two passant (positive) test cases failed to execute, indicating a potential issue with a core functionality.

- **Passant Cases (Core functionality): 1/2 Passed**
- **Non-Passant Cases (Error handling): 2/2 Passed**

---

## Summary

| Case | Type | Category | Verdict |
|---|---|---|---|
| `web_passant_homepage_books` | web | passant | PASS |
| `web_nonpassant_404_page` | web | non passant | PASS |
| `api_passant_get_post_1` | api | passant | FAIL |
| `api_nonpassant_get_post_99999` | api | non passant | PASS |

---

## Test Case Details

### `web_passant_homepage_books`: PASS

*   **Step 1:** Navigate to https://books.toscrape.com
    *   **Action:** `browser_navigate(url='https://books.toscrape.com')`
    *   **Observed State:** Page URL: https://books.toscrape.com/, Page Title: All products | Books to Scrape - Sandbox
    *   **Proof:**
        ![step](job_0_web_passant_homepage_books_01_loaded.png)

*   **Step 2:** Verify book titles and prices are displayed
    *   **Action:** `browser_evaluate(function='() => { ... }')`
    *   **Observed State:** {'titlesFound': True, 'pricesFound': True, 'message': 'Verification complete.'}
    *   **Proof:**
        ![step](job_0_web_passant_homepage_books_02_books_displayed.png)

*   **Step 3:** Verify page title contains 'Books to Scrape'
    *   **Action:** `browser_evaluate(function='() => document.title')`
    *   **Observed State:** "All products | Books to Scrape - Sandbox"
    *   **Proof:**
        ![step](job_0_web_passant_homepage_books_03_page_title_verified.png)

### `web_nonpassant_404_page`: PASS

*   **Step 1:** Navigate to https://books.toscrape.com/this-page-does-not-exist-404
    *   **Action:** `URL: https://books.toscrape.com/this-page-does-not-exist-404`
    *   **Observed State:** Page URL: https://books.toscrape.com/this-page-does-not-exist-404, Page Title: 404 Not Found
    *   **Proof:**
        ![step](job_1_web_nonpassant_404_page_01_loaded.png)

*   **Step 2:** Verify the page displays a 'Not Found' or 404 error message
    *   **Action:** `Evaluated JavaScript: () => document.body.innerText.includes('404') or document.body.innerText.includes('Not Found')`
    *   **Observed State:** true
    *   **Proof:**
        ![step](job_1_web_nonpassant_404_page_01_loaded.png)

### `api_passant_get_post_1`: FAIL

*   **Description:** GET /posts/1 must return 200 with a JSON body containing 'title'.
*   **Result:** The test execution failed to produce a result for this case. No steps or evidence are available.

### `api_nonpassant_get_post_99999`: PASS

*   **Step 1:** Send GET request to https://jsonplaceholder.typicode.com/posts/99999
    *   **API Proof:**
        ```json
        {
          "request": {
            "method": "GET",
            "url": "https://jsonplaceholder.typicode.com/posts/99999",
            "headers": {}
          },
          "response": {
            "status_code": 404,
            "json": {}
          }
        }
        ```
