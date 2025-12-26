import math
book= 24.95
discount=0.4
shipping_first_copy=3
shipping_copies=0.75

cost_first_copy=book*discount*shipping_first_copy
cost_copies=book*discount*shipping_copies*60
total_cost=cost_first_copy + cost_copies

print(total_cost)
ans= math.sqrt(2)
print(ans)
