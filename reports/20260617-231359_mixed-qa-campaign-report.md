# Mixed QA Campaign Report

**Executive Verdict: The system partially meets the requirements.**

Out of 4 test cases, 3 passed and 1 failed. The failure was due to a missing result for a 'passant' case, indicating an issue in the test execution itself. The 'non passant' cases behaved as expected, demonstrating correct error handling.

- **Total Cases:** 4
- **Passed:** 3
- **Failed:** 1

**Breakdown by Category:**
- **Passant (should pass):** 1/2 passed
- **Non Passant (should be rejected):** 2/2 passed

## Summary

| Case | Type | Category | Verdict |
|---|---|---|---|
| web-passant-homepage | web | passant | PASS |
| web-nonpassant-404 | web | non passant | PASS |
| api-passant-get-post-1 | api | passant | FAIL |
| api-nonpassant-get-post-99999 | api | non passant | PASS |

---

## web-passant-homepage: PASS

### Step 1: Navigate to https://books.toscrape.com
- **Action:** Navigate to https://books.toscrape.com
- **Request:** `browser_navigate(url='https://books.toscrape.com')`
- **Response:** Page URL: https://books.toscrape.com/, Page Title: All products | Books to Scrape - Sandbox
- **Proof:**
![step](reports/screenshots/job_0_web_passant_homepage_01_loaded.png)

### Step 2: Verify book titles and prices are visible and page title contains 'Books to Scrape'
- **Action:** Verify book titles and prices are visible and page title contains 'Books to Scrape'
- **Request:** `browser_snapshot() and browser_evaluate(() => document.title)`
- **Response:** Snapshot shows multiple book titles (e.g., 'A Light in the Attic') and prices (e.g., '£51.77'). Page title is 'All products | Books to Scrape - Sandbox', which contains 'Books to Scrape'.
- **Proof:**
![step](reports/screenshots/job_0_web_passant_homepage_02_content_verified.png)

---

## web-nonpassant-404: PASS

### Step 1: Navigate to the non-existent URL
- **Action:** Navigate to the non-existent URL
- **Request:** Navigate to https://books.toscrape.com/this-page-does-not-exist-404
- **Response:** Page URL: https://books.toscrape.com/this-page-does-not-exist-404, Page Title: 404 Not Found
- **Proof:**
![step](reports/screenshots/job_1_web_nonpassant_404_01_loaded.png)

### Step 2: Verify the page displays a 'Not Found' or 404 error message
- **Action:** Verify the page displays a 'Not Found' or 404 error message
- **Request:** Evaluate JavaScript: document.body.innerText.includes('Not Found') || document.body.innerText.includes('404')
- **Response:** true (Page content contains 'Not Found' or '404')
- **Proof:**
![step](reports/screenshots/job_1_web_nonpassant_404_01_loaded.png)

---

## api-passant-get-post-1: FAIL

### Step 1: Verify GET /posts/1 returns status 200 with a title in the JSON body.
- **Action:** Verify GET /posts/1 returns status 200 with a title in the JSON body.
- **Response:** Execution failed: No results were returned for this test case.

---

## api-nonpassant-get-post-99999: PASS

### Step 1: Send GET request to /posts/99999
- **Action:** Send GET request to /posts/99999
- **Proof:**
```json
{
  "request": {
    "method": "GET",
    "url": "https://jsonplaceholder.typicode.com/posts/99999",
    "headers": {}
  },
  "response": {
    "status": 404,
    "body": {}
  }
}
```
