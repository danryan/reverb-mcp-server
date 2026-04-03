# Reverb Airtable Listings Tracker — Design Spec

**Date:** 2026-04-03
**Status:** Approved

## Overview

A single Airtable table in the existing "listings" base that tracks all Reverb listings across their full lifecycle — from draft through sold — with enough data for inventory management and basic sales/tax record-keeping.

## Table

**Base:** listings (`appdhRMkZVz7ndpl6`)
**Table:** Listings (rename from "Table 1", `tbl9uwA9S0fTXsYPk`)

## Schema

| Field | Airtable Type | Source | Notes |
|---|---|---|---|
| Title | Single line text (primary) | `title` | Full listing title |
| Reverb ID | Number | `id` | Unique Reverb listing ID |
| Make | Single line text | `make` | e.g. Roland |
| Model | Single line text | `model` | e.g. JX-08 |
| Year | Single line text | `title` (parsed) | Fuzzy — "2021 - Present", "1980s" |
| Category | Single line text | `categories[0].name` | Requires per-listing fetch; blank on initial import |
| Condition | Single select | `condition.display_name` | Excellent, Very Good, Good, Fair, Poor, Mint, Brand New |
| Price | Currency (USD) | `price.amount` | List price at time of import |
| Status | Single select | `state.slug` | Draft, Live, Ended, Sold |
| Listed Date | Date | `created_at` | When listing was created |
| Published Date | Date | `published_at` | When listing went live; blank for drafts |
| Sold Date | Date | (manual / future) | Not available from listing API; populated manually or via orders |
| Reverb Slug | URL | `slug` | Full URL: `https://reverb.com/item/{slug}` |

## Data Source

Populated via the `find_my_listings` tool (state=all, paginated). 11 listings across 2 pages at time of design.

## Known Gaps

- **Category:** Not returned by the listing list endpoint. Would require one `get_listing` call per item to populate. Left blank on initial import.
- **Sold Date:** Not available on listing objects. Would need to be cross-referenced with orders or populated manually after the fact.

## Out of Scope

- Fee tracking / net payout calculation (use a formula field if needed)
- Multi-currency support (all current listings are USD)
- Photo attachments
- Shipping profile data
- Auto-sync / webhooks (this is a manual import)
