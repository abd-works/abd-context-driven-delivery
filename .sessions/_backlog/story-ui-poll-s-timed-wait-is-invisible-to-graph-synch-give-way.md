# Story UI poll's timed wait is invisible to graph synch give_way

From the review of card d2da51596261 (8adb688ae). WaitedLock.take_within (harness/agent_tools/thread_waits.py), used by EditTurn.acquire(timeout) in change_log.py, does not register the caller as a waiter as take() does, so GraphSynch's give_way (graph_synch.py line 67) does not let a waiting Story UI poll in. During a long synch the Story UI can show "catching up" until the synch ends. Rare; fixing it touches the lock every edit uses, so it needs a heavy spec. Level 5.
