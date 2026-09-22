# Day 1 Exercise — Coffee Shop Order System (your scratchpad)

Requirement: "Build a system to manage a coffee shop's orders."

---

## Q1. Candidate objects (entity + one-line responsibility)

- <Orders> — <track and manage orders, contains order details, give price details>
- <Items> — <Item name and its price no behaviour right now>
<coffeeShop> <class which has list of items and manages do orders
- ...

## Q2. Owner of `calculate total price of an order`

- **Chosen owner:**orders
- **Why:**
- **Considered but rejected:** <coffeshop> —  because ... we dont need to ask every item price and sum in different class as it belongs to order

## Q3. State that must be encapsulated

- **State:** orders it stores its own order data , and also it stores its own price calculation and its info
- **Invariant it protects:**

---

_(Write your answers above, then tell me in chat. I'll critique before revealing the model.)_
