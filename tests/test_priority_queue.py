from ecommerce_stream.data_structures.priority_queue import OrderPriorityQueue


def test_priority_queue_orders_by_priority():
    pq = OrderPriorityQueue()

    pq.push(priority=2, timestamp_ms=1000, order="scheduled")
    pq.push(priority=1, timestamp_ms=1001, order="standard")
    pq.push(priority=0, timestamp_ms=1002, order="express")

    assert pq.pop() == "express"
    assert pq.pop() == "standard"
    assert pq.pop() == "scheduled"


def test_priority_queue_fifo_with_same_priority():
    pq = OrderPriorityQueue()

    pq.push(priority=1, timestamp_ms=1000, order="standard_1")
    pq.push(priority=1, timestamp_ms=1000, order="standard_2")
    pq.push(priority=1, timestamp_ms=1000, order="standard_3")

    assert pq.pop() == "standard_1"
    assert pq.pop() == "standard_2"
    assert pq.pop() == "standard_3"


def test_priority_queue_peek():
    pq = OrderPriorityQueue()

    pq.push(priority=1, timestamp_ms=1000, order="standard")
    pq.push(priority=0, timestamp_ms=1001, order="express")

    assert pq.peek() == "express"
    assert len(pq) == 2