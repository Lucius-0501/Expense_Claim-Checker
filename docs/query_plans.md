# Query plans on the 50,000-row history

## Duplicate check: before index
```
Limit  (cost=0.00..1786.00 rows=1 width=4) (actual time=2.548..2.548 rows=0 loops=1)
  Buffers: shared hit=536
  ->  Seq Scan on claim_history  (cost=0.00..1786.00 rows=1 width=4) (actual time=2.546..2.547 rows=0 loops=1)
        Filter: ((expense_date = '2025-06-01'::date) AND (amount = '500'::numeric) AND (upper(bill_no) = 'H0025000'::text) AND (lower(vendor) = 'green bowl'::text))
        Rows Removed by Filter: 50000
        Buffers: shared hit=536
Planning:
  Buffers: shared hit=30
Planning Time: 0.169 ms
Execution Time: 2.562 ms
```

## Duplicate check: after index
```
Limit  (cost=0.41..8.44 rows=1 width=4) (actual time=0.018..0.019 rows=0 loops=1)
  Buffers: shared read=3
  ->  Index Scan using history_duplicate on claim_history  (cost=0.41..8.44 rows=1 width=4) (actual time=0.018..0.018 rows=0 loops=1)
        Index Cond: ((upper(bill_no) = 'H0025000'::text) AND (lower(vendor) = 'green bowl'::text) AND (expense_date = '2025-06-01'::date) AND (amount = '500'::numeric))
        Buffers: shared read=3
Planning:
  Buffers: shared hit=18 read=2
Planning Time: 0.148 ms
Execution Time: 0.030 ms
```

## Employee date range: before index
```
Limit  (cost=1411.32..1411.36 rows=16 width=38) (actual time=2.603..2.605 rows=13 loops=1)
  Buffers: shared hit=536
  ->  Sort  (cost=1411.32..1411.36 rows=16 width=38) (actual time=2.602..2.603 rows=13 loops=1)
        Sort Key: expense_date
        Sort Method: quicksort  Memory: 25kB
        Buffers: shared hit=536
        ->  Seq Scan on claim_history  (cost=0.00..1411.00 rows=16 width=38) (actual time=0.079..2.593 rows=13 loops=1)
              Filter: ((expense_date >= '2025-03-01'::date) AND (expense_date <= '2025-04-30'::date) AND (employee_id = 'H-042'::text))
              Rows Removed by Filter: 49987
              Buffers: shared hit=536
Planning:
  Buffers: shared hit=24
Planning Time: 0.098 ms
Execution Time: 2.614 ms
```

## Employee date range: after index
```
Limit  (cost=60.80..60.84 rows=16 width=38) (actual time=0.042..0.044 rows=13 loops=1)
  Buffers: shared hit=13 read=2
  ->  Sort  (cost=60.80..60.84 rows=16 width=38) (actual time=0.042..0.043 rows=13 loops=1)
        Sort Key: expense_date
        Sort Method: quicksort  Memory: 25kB
        Buffers: shared hit=13 read=2
        ->  Bitmap Heap Scan on claim_history  (cost=4.49..60.48 rows=16 width=38) (actual time=0.019..0.034 rows=13 loops=1)
              Recheck Cond: ((employee_id = 'H-042'::text) AND (expense_date >= '2025-03-01'::date) AND (expense_date <= '2025-04-30'::date))
              Heap Blocks: exact=13
              Buffers: shared hit=13 read=2
              ->  Bitmap Index Scan on history_employee_date  (cost=0.00..4.49 rows=16 width=0) (actual time=0.014..0.014 rows=13 loops=1)
                    Index Cond: ((employee_id = 'H-042'::text) AND (expense_date >= '2025-03-01'::date) AND (expense_date <= '2025-04-30'::date))
                    Buffers: shared read=2
Planning:
  Buffers: shared hit=9
Planning Time: 0.053 ms
Execution Time: 0.058 ms
```
