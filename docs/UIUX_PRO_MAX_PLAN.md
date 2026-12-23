# Ke hoach trau chuot UI theo UI UX Pro Max

Sinh bang `search.py`. Luat chu du an (ai/rules/DECISIONS.md) thang; goi y cua kho chi la tham khao.

## icon only button accessibility
## UI Pro Max Search Results
**Domain:** ux | **Query:** icon only button accessibility
**Source:** ux-guidelines.csv | **Found:** 3 results

### Result 1
- **Category:** Accessibility
- **Issue:** Color Only
- **Platform:** All
- **Description:** Don't convey information by color alone
- **Do:** Use icons/text in addition to color
- **Don't:** Red/green only for error/success
- **Code Example Good:** Red text + error icon
- **Code Example Bad:** Red border only for error
- **Severity:** High

### Result 2
- **Category:** Forms
- **Issue:** Submit Button Not Pre-Disabled
- **Platform:** All
- **Description:** A submit button disabled until the form is valid hides what is missing, and disabled buttons have poor contrast
- **Do:** Keep submit enabled and validate on click so the errors show what to fix; disable it only while the request is in flight, with a spinner, and send an idempotency key so a double click creates one record
- **Don't:** Disable submit until every field passes, or leave it clickable with no in-flight guard
- **Code Example Good:** <button type="submit" disabled={isSubmitting}>{isSubmitting ? 'Saving…' : 'Save'}</button>
- **Code Example Bad:** <button type="submit" disabled={!isValid}>Save</button>

## mobile touch target spacing
## UI Pro Max Search Results
**Domain:** ux | **Query:** mobile touch target spacing
**Source:** ux-guidelines.csv | **Found:** 3 results

### Result 1
- **Category:** Touch
- **Issue:** Touch Spacing
- **Platform:** Mobile
- **Description:** Adjacent touch targets need adequate spacing
- **Do:** Minimum 8px gap between touch targets
- **Don't:** Tightly packed clickable elements
- **Code Example Good:** gap-2 between buttons
- **Code Example Bad:** gap-0 or gap-1
- **Severity:** Medium

### Result 2
- **Category:** Touch
- **Issue:** Touch Target Size
- **Platform:** Mobile
- **Description:** Touch target guidance depends on platform and web context
- **Do:** Use 44pt on iOS and 48dp on Android; for web use the separate WCAG Target Size rule
- **Don't:** Treat one unit or minimum as universal across platforms
- **Code Example Good:** iOS 44pt; Android 48dp; Web 24 CSS px plus WCAG exceptions
- **Code Example Bad:** w-6 h-6 buttons

## loading skeleton feedback
## UI Pro Max Search Results
**Domain:** ux | **Query:** loading skeleton feedback
**Source:** ux-guidelines.csv | **Found:** 3 results

### Result 1
- **Category:** Feedback
- **Issue:** Loading Indicators
- **Platform:** All
- **Description:** Loading feedback should match the expected wait and avoid flashing for near-instant work
- **Do:** Follow platform and component guidance; preserve layout focus and accessible busy status
- **Don't:** Apply one timing threshold to every operation or leave long waits unexplained
- **Code Example Good:** Stable skeleton or progress with aria-busy
- **Code Example Bad:** Flickering spinner or frozen UI
- **Severity:** High

### Result 2
- **Category:** Animation
- **Issue:** Loading States
- **Platform:** All
- **Description:** Show feedback during async operations
- **Do:** Use skeleton screens or spinners
- **Don't:** Leave UI frozen with no feedback
- **Code Example Good:** animate-pulse skeleton
- **Code Example Bad:** Blank screen while loading

## data table dense responsive
## UI Pro Max Search Results
**Domain:** ux | **Query:** data table dense responsive
**Source:** ux-guidelines.csv | **Found:** 3 results

### Result 1
- **Category:** Responsive
- **Issue:** Table Handling
- **Platform:** Web
- **Description:** Tables can overflow on mobile
- **Do:** Use horizontal scroll or card layout
- **Don't:** Wide tables breaking layout
- **Code Example Good:** overflow-x-auto wrapper
- **Code Example Bad:** Table overflows viewport
- **Severity:** Medium

### Result 2
- **Category:** Data Entry
- **Issue:** Bulk Actions
- **Platform:** Web
- **Description:** Editing one by one is tedious
- **Do:** Allow multi-select and bulk edit
- **Don't:** Single row actions only
- **Code Example Good:** Checkbox column + Action bar
- **Code Example Bad:** Repeated actions per row

## chart legend axis readability
## UI Pro Max Search Results
**Domain:** ux | **Query:** chart legend axis readability
**Source:** ux-guidelines.csv | **Found:** 3 results

### Result 1
- **Category:** Content
- **Issue:** Number Formatting
- **Platform:** All
- **Description:** Format large numbers for readability
- **Do:** Use thousand separators or abbreviations
- **Don't:** Long unformatted numbers
- **Code Example Good:** 1.2K or 1,234
- **Code Example Bad:** 1234567
- **Severity:** Low

### Result 2
- **Category:** Typography
- **Issue:** Line Height
- **Platform:** All
- **Description:** Adequate line height improves readability
- **Do:** Use 1.5-1.75 for body text
- **Don't:** Cramped or excessive line height
- **Code Example Good:** leading-relaxed (1.625)
- **Code Example Bad:** leading-none (1)

## modal dialog focus
## UI Pro Max Search Results
**Domain:** ux | **Query:** modal dialog focus
**Source:** ux-guidelines.csv | **Found:** 3 results

### Result 1
- **Category:** Accessibility
- **Issue:** Modal Dialog Focus
- **Platform:** Web
- **Description:** A modal dialog must move focus inside on open, trap Tab while open and return focus to its opener on close
- **Do:** Move focus into the dialog when it opens; keep Tab and Shift+Tab inside while it is open; close it with Escape; on close return focus to the control that opened it, or to the next logical element if that control is gone
- **Don't:** Leave focus on the page behind the dialog, let Tab reach background content, or reset focus to the top of the page after closing
- **Code Example Good:** dialog.showModal(); dialog.addEventListener('close', () => opener.focus());
- **Code Example Bad:** <div class="modal" style="display:block"> with no focus move or Escape handling
- **Severity:** High

### Result 2
- **Category:** Interaction
- **Issue:** Focus States
- **Platform:** All
- **Description:** Keyboard focus, including controls inside a modal, needs a visible indicator
- **Do:** Use a visible focus ring on every interactive control, including modal controls
- **Don't:** Remove focus outline without replacement
- **Code Example Good:** focus:ring-2 focus:ring-blue-500
- **Code Example Bad:** outline-none without alternative
