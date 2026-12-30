"""Which benchmark tasks are taught, which are kept back, and which are out of reach.

Written on 2026-12-23, before anything was trained, and not changed because of a score."""
from __future__ import annotations

from typing import Tuple

# Need dragging, drawing, hovering, holding, scrolling to a point, a picture, or good timing.
# The body can only click, type and choose, so these are not attempted and count as failed
# wherever a score over the whole benchmark is given.
OUT_OF_REACH: Tuple[str, ...] = (
    "bisect-angle", "button-delay", "chase-circle", "circle-center", "click-scroll-list",
    "count-sides", "daily-calendar", "drag-box", "drag-circle", "drag-cube", "drag-items",
    "drag-items-grid", "drag-shapes", "drag-shapes-2", "drag-single-shape", "drag-sort-numbers",
    "draw-circle", "draw-line", "find-midpoint", "form-sequence", "highlight-text",
    "highlight-text-2", "hover-shape", "moving-items", "number-checkboxes", "resize-textarea",
    "right-angle", "scroll-text-2", "sign-agreement", "simon-says", "stock-market", "terminal",
    "use-colorwheel", "use-colorwheel-2", "use-slider", "use-slider-2", "visual-addition")

# Kept back: never seen in school. The first group are close cousins of taught tasks, the
# second are not.
KEPT_BACK_NEAR: Tuple[str, ...] = (
    "click-test-2", "click-dialog-2", "click-checkboxes-large", "enter-text-dynamic",
    "login-user-popup", "click-tab-2-hard", "email-inbox-important", "multi-orderings")
KEPT_BACK_FAR: Tuple[str, ...] = (
    "click-option", "phone-book", "navigate-tree", "form-sequence-3", "read-table",
    "social-media", "unicode-test", "copy-paste")
KEPT_BACK = KEPT_BACK_NEAR + KEPT_BACK_FAR

# The same page as a taught task but with a slower animation, or a second wording of it.
TWINS: Tuple[str, ...] = (
    "book-flight", "choose-date", "click-collapsible", "click-collapsible-2", "click-pie",
    "use-autocomplete", "click-test-transfer", "click-checkboxes-transfer", "email-inbox-nl-turk",
    "email-inbox-forward-nl-turk", "email-inbox-noscroll")

SCHOOL: Tuple[str, ...] = (
    "ascending-numbers", "book-flight-nodelay", "buy-ticket", "choose-date-easy",
    "choose-date-medium", "choose-date-nodelay", "choose-list", "click-button",
    "click-button-sequence", "click-checkboxes", "click-checkboxes-soft",
    "click-collapsible-nodelay", "click-collapsible-2-nodelay", "click-color", "click-dialog",
    "click-link", "click-menu", "click-menu-2", "click-pie-nodelay", "click-shades",
    "click-shape", "click-tab", "click-tab-2", "click-tab-2-easy", "click-tab-2-medium",
    "click-test", "click-widget", "copy-paste-2", "count-shape", "email-inbox",
    "email-inbox-delete", "email-inbox-forward", "email-inbox-forward-nl", "email-inbox-reply",
    "email-inbox-star-reply", "enter-date", "enter-password", "enter-text", "enter-text-2",
    "enter-time", "find-greatest", "find-word", "focus-text", "focus-text-2", "form-sequence-2",
    "generate-number", "grid-coordinate", "guess-number", "hot-cold", "identify-shape",
    "login-user", "multi-layouts", "odd-or-even", "order-food", "read-table-2", "scroll-text",
    "search-engine", "simple-algebra", "simple-arithmetic", "social-media-all",
    "social-media-some", "text-editor", "text-transform", "tic-tac-toe",
    "use-autocomplete-nodelay", "use-spinner")

# Screens are drawn from numbered seeds. Each use has its own range, so nothing met in the
# exam was ever met before it.
SCHOOL_SEEDS = 1_000_000_000
TRIAL_SEEDS = 10_000_000  # for choosing between designs
EXAM_SEEDS = 50_000_000  # opened once, at the end

JOB_STOPS = (4_000, 16_000, 64_000)  # moments lived with the kept-back tasks before each exam
