# Branch stock

We use MySQL to record how many units of each product we have at each branch.

## Tables

| Table | What it stores |
| --- | --- |
| `branches` | The ID and name of each branch. Each branch has a different name. |
| `users` | Each user’s sign-in details, role, and branch. |
| `stock` | Each row shows the quantity of one product at one branch. |

![The arrows show how each branch is linked to its employees and stock.](erd.png)

## Employees and branches

Each employee signs in with their own `username`. We use `password_hash` to check the password at sign-in. The `role` field shows whether the user is an admin or an employee.

The admin manages user accounts. When `is_active` is `false`, the user cannot sign in. Their account stays in the database.

Each employee’s `branch_id` identifies the branch where they work. Employees can add or remove stock only at their own branch. The admin account has no branch.

## Stock at each branch

The Riyadh branch has 5 laptops. The Al Kharj branch has 2 of the same model. We record them in two rows in `stock`, one for each branch. If an employee removes one laptop from Riyadh’s stock, Riyadh has 4 left. Al Kharj still has 2.

We use `branch_id` and `product_id` together to find a stock row. Each branch has one row for each product it stocks. We store the number of units in `quantity`.

Employees add or remove whole units. When the quantity reaches 0, we keep the row. The quantity cannot go below 0.

We get the product ID, name, and price from the Product API. We check the product ID with the API whenever the stock changes.

## Checking a stock change

The employee page reads the branch from the signed-in account. It checks the product with the supplier before saving a change. The stock function accepts a positive whole number and rejects a removal if there are too few units. The database checks the branch ID and keeps the final quantity at zero or above.

A stock change runs in one transaction. Writers lock the employee and the branch before changing a balance. Two employees updating the same branch must take turns. This also covers the first delivery of a product, when its stock row does not exist yet.
