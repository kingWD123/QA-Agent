# Mixed QA Campaign Report

## Executive Verdict

The system does not fully meet the requirements. Out of 4 total cases, 2 passed and 2 did not.

*   **Passant cases:** 2/2 passed.
*   **Non-passant cases:** 0/2 passed. One case failed due to a technical error during execution, and the other is inconclusive as its results were not available.

## Summary

| Case | Type | Category | Verdict |
| :--- | :--- | :--- | :--- |
| web\_books\_home\_pass | web | passant | PASS |
| web\_404\_non\_pass | web | non passant | FAIL |
| api\_get\_post\_1\_pass | api | passant | PASS |
| api\_get\_post\_non\_existent\_non\_pass | api | non passant | INCONCLUSIVE |

---

### web\_books\_home\_pass (PASS)

**Step 1: Navigate to https://books.toscrape.com**
*   **Action:** `browser_navigate(url='https://books.toscrape.com')`
*   **Response:** Page loaded successfully. URL: https://books.toscrape.com/, Title: All products | Books to Scrape - Sandbox
*   **Proof:**
![step](job_0_web_books_home_pass_01_loaded.png)

**Step 2: Verify that book titles and prices are visible on the page.**
*   **Action:** `browser_snapshot()`
*   **Response:** Found multiple book titles (e.g., 'A Light in the Attic', 'Tipping the Velvet') and prices (e.g., '£51.77', '£53.74') in the page snapshot.
*   **Proof:**
![step](job_0_web_books_home_pass_02_verified.png)

**Step 3: Verify that the page title contains 'Books to Scrape'.**
*   **Action:** Page title check
*   **Response:** Page title 'All products | Books to Scrape - Sandbox' contains 'Books to Scrape'.
*   **Proof:**
![step](job_0_web_books_home_pass_02_verified.png)

---

### web\_404\_non\_pass (FAIL)

**Step 1: Navigate to https://books.toscrape.com/this-page-does-not-exist-404**
*   **Action:** `browser_navigate(url='https://books.toscrape.com/this-page-does-not-exist-404')`
*   **Response:** Error: Browser is already in use for C:\Users\22177\AppData\Local\ms-playwright-mcp\mcp-chrome-756b72d, use --isolated to run multiple instances of the same browser
*   **Proof:** Navigation failed due to environment issue.

---

### api\_get\_post\_1\_pass (PASS)

**Step 1: Verify GET /posts/1 returns status 200 with 'title' in the JSON body.**
*   **Action:** `http_request(method='GET', url='https://jsonplaceholder.typicode.com/posts/1')`
*   **Response:** The endpoint returned status 200 and the response body included the 'title' field as expected.
*   **Proof:**
```json
{
  "request": {
    "method": "GET",
    "url": "https://jsonplaceholder.typicode.com/posts/1"
  },
  "response": {
    "status_code": 200,
    "json": {
      "userId": 1,
      "id": 1,
      "title": "sunt aut facere repellat provident occaecati excepturi optio reprehenderit",
      "body": "quia et suscipit\\nsuscipit recusandae consequuntur expedita et cum\\nreprehenderit molestiae ut ut quas totam\\nnostrum rerum est autem sunt rem eveniet architecto"
    }
  }
}
```

---

### api\_get\_post\_non\_existent\_non\_pass (INCONCLUSIVE)

**Step 1: Verify GET /posts/99999 returns status 404.**
*   **Action:** `http_request(method='GET', url='https://jsonplaceholder.typicode.com/posts/99999')`
*   **Response:** The test job failed to execute, and no result was returned. The outcome is inconclusive.
*   **Proof:** No evidence available due to execution failure.