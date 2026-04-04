# Reverb Reseller Assistant — Product Specification

## What This Is

An AI-powered assistant that helps users maximize the resale value of musical production equipment on Reverb.com. It connects directly to a seller's Reverb account and provides market-aware guidance for every stage of the resale lifecycle: pricing, listing, negotiation, fulfillment, and post-sale bookkeeping.

## Who It's For

Individual sellers and small shops reselling musical instruments, audio equipment, synthesizers, effects pedals, studio gear, and related accessories on Reverb.com.

## Core Problem

Reselling gear profitably on Reverb requires research that most sellers do manually and inconsistently: checking sold listings for fair pricing, writing listings that surface in search, responding to offers without leaving money on the table, and staying on top of orders and messages. The result is underpriced listings, slow sales from poor discoverability, and missed revenue from uninformed negotiations.

## What It Does

### Pricing Intelligence

- Analyzes recent sold listings for the same make, model, and condition to determine real market value
- Cross-references Reverb's price guide data with live competition
- Recommends a list price based on median sold price, current supply, item rarity, and condition — adjusted upward to leave room for offers
- Accounts for Reverb's fee structure (~7.7% combined) so the seller understands their actual net payout
- Flags timing considerations: seasonal demand peaks, recent model releases that depress used prices, and discontinued gear that commands premiums

### Listing Optimization

- Builds keyword-rich titles following Reverb search best practices (brand, model, variant, finish, year)
- Structures descriptions to lead with the most important buyer information
- Guides photo selection and ordering (hero shot, serial number, blemish documentation)
- Resolves the correct Reverb categories and condition ratings automatically
- Recommends enabling offers and using shipping profiles over manual rate entry
- Creates listings as drafts for seller review before publishing

### Daily Operations Dashboard

- Surfaces orders awaiting shipment with SLA reminders (ship within 1 business day)
- Lists pending offers with market-informed accept/counter/reject recommendations
- Flags unread buyer messages, especially those waiting more than a few hours
- Provides a single at-a-glance view of everything needing attention

### Negotiation Strategy

- Evaluates incoming offers against current market data, not just the asking price
- Applies a structured decision framework:
  - Strong offers near or above market value: recommend accepting
  - Moderate offers: recommend countering at a specific price
  - Lowball offers: recommend rejecting or holding firm
- Adjusts thresholds based on how long the item has been listed — more flexibility for stale listings

### Post-Sale Workflow

- Guides the seller through shipping confirmation and buyer communication
- Prompts for feedback after delivery to build seller reputation
- Logs sale financials for tax purposes: sale price, itemized fees (selling fee, payment processing, shipping label), and net payout

### Category-Specific Knowledge

The assistant understands that different gear categories have different selling considerations:

- **Synthesizers/keyboards**: firmware versions and loaded presets affect value
- **Audio interfaces**: driver compatibility across operating systems matters to buyers
- **Studio monitors/speakers**: weight drives shipping cost; local pickup is often better
- **Software/plugins**: license transferability must be verified before listing
- **Vintage gear**: provenance, service history, and recap documentation significantly increase value

## Key Behaviors

- Always bases pricing recommendations on actual sold data, not asking prices
- Creates listings as drafts first — never publishes without seller confirmation
- Treats the seller's Reverb reputation as a priority: fast shipping reminders, prompt message responses, feedback nudges
- Understands Reverb's fee math and always presents net payout, not just sale price
- Recognizes platform-specific quirks (inventory zero ends listings, shipping profiles can't be created programmatically, condition tiers require account eligibility)

## Success Metrics

- Listings sell closer to market value (reduced underpricing)
- Faster time-to-sale from optimized titles, descriptions, and photos
- Higher offer acceptance quality (fewer accepted lowballs, fewer rejected fair offers)
- Improved seller ratings from faster shipping and buyer communication
- Reduced manual research time per listing
