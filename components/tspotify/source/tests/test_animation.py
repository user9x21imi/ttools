from tspotify.animation import Animation, DirtyRegions, FrameScheduler


def test_animation_is_time_based_and_reversible():
    clock = [0.0]
    animation = Animation(duration=1.0, now=lambda: clock[0]).to(1.0)
    clock[0] = 0.5
    middle = animation.value_at()
    assert 0.0 < middle < 1.0
    animation.to(0.0)
    clock[0] += 0.5
    assert animation.value_at() < middle


def test_scheduler_adapts_between_idle_and_active_rates():
    clock = [0.0]
    scheduler = FrameScheduler(idle_fps=5, active_fps=20, now=lambda: clock[0])
    assert scheduler.due()
    assert scheduler.wait_ms() == 200
    clock[0] += 0.2
    assert scheduler.due(active=True)
    assert 45 <= scheduler.wait_ms() <= 50


def test_dirty_regions_are_consumed_once():
    regions = DirtyRegions()
    regions.add(1, 2, 3, 4)
    assert regions
    assert regions.take() == [(1, 2, 3, 4)]
    assert not regions


def test_dirty_regions_merge_overlapping_and_adjacent_cells():
    regions = DirtyRegions()
    regions.add(1, 2, 3, 4)
    regions.add(3, 5, 2, 4)
    regions.add(20, 1, 1, 2)
    assert regions.take() == [(1, 2, 4, 7), (20, 1, 1, 2)]
