"""Pure tests: packing, validation, ordered route, protobuf evidence."""
import copy
import json
import unittest
from types import SimpleNamespace
import policy as p


def sample_job():
    return {
        'schema_version': 1, 'id': 'campus-supply-test', 'capacity': 7, 'upper_floor': 2,
        'waypoints': {
            'pickup': {'x': 3.2, 'y': 0}, 'upstairs': {'floor': 2, 'x': 4.6, 'y': 0},
            'ground': {'floor': 1, 'x': 4.6, 'y': 0},
            'cabin': {'ground': {'floor': 1, 'x': 6.6, 'y': 0},
                      'upstairs': {'floor': 2, 'x': 6.6, 'y': 0}},
        },
        'stops': [{'id': 'hall', 'point': {'x': 4.0, 'y': 0}},
                  {'id': 'club', 'point': {'x': 3.0, 'y': 0}}],
        'orders': [
            {'id': 'A1', 'stop': 'hall', 'weight': 3, 'priority': 2},
            {'id': 'B1', 'stop': 'club', 'weight': 2, 'priority': 5},
            {'id': 'A2', 'stop': 'hall', 'weight': 1, 'priority': 1},
            {'id': 'B2', 'stop': 'club', 'weight': 3, 'priority': 8},
            {'id': 'A3', 'stop': 'hall', 'weight': 2, 'priority': 5},
            {'id': 'B3', 'stop': 'club', 'weight': 5, 'priority': 7},
        ],
    }


class PlanningTests(unittest.TestCase):
    def test_priority_beats_greedy_weight_and_preserves_deferred(self):
        plan = p.plan_delivery(p.validate_job(sample_job()))
        self.assertEqual(plan['packed_weight'], 7)
        self.assertEqual(plan['packed_ids'], ['B1', 'B2', 'A3'])
        self.assertEqual(plan['deferred_ids'], ['A1', 'A2', 'B3'])
        self.assertEqual(plan['handoff_ids'], {'hall': ['A3'], 'club': ['B1', 'B2']})

    def test_capacity_is_configurable_and_single_order_fits_exactly(self):
        job = sample_job()
        job['capacity'] = 5
        plan = p.plan_delivery(p.validate_job(job))
        self.assertEqual(plan['packed_ids'], ['B1', 'B2'])
        self.assertEqual(plan['deferred_ids'], ['A1', 'A2', 'A3', 'B3'])
        job['capacity'] = 1
        plan = p.plan_delivery(p.validate_job(job))
        self.assertEqual(plan['packed_ids'], ['A2'])
        self.assertEqual(plan['packed_weight'], 1)

    def test_priority_sign_and_ties_are_stable(self):
        job = sample_job()
        for order in job['orders']:
            order['priority'] = -order['priority']
        plan = p.plan_delivery(p.validate_job(job))
        self.assertEqual(plan['packed_ids'], [])
        self.assertEqual(plan['packed_weight'], 0)
        self.assertEqual(plan['deferred_ids'], [o['id'] for o in job['orders']])
        job['orders'] = [dict(order, priority=0, weight=1) for order in job['orders']]
        job['capacity'] = 2
        self.assertEqual(p.plan_delivery(p.validate_job(job))['packed_ids'], [])
        job['orders'] = [dict(order, priority=1, weight=1) for order in job['orders']]
        self.assertEqual(p.plan_delivery(p.validate_job(job))['packed_ids'], ['A1', 'B1'])

    def test_pickup_first_and_grouped_stop_pass(self):
        job = p.validate_job(sample_job())
        steps = p.plan_delivery(job)['steps']
        self.assertTrue(p.route_invariants_hold(job, steps))
        self.assertEqual([s['key'] for s in steps if s['kind'] == 'move'],
                         ['pickup', 'ground', 'hall', 'club', 'upstairs', 'return'])
        self.assertEqual(steps[0]['key'], 'pickup')
        self.assertEqual(steps[0]['floor'], 1)
        self.assertEqual(steps[-1]['key'], 'return')
        self.assertEqual(steps[-1]['point'], {'x': 3.2, 'y': 0})
        self.assertEqual([s['floor'] for s in steps if s['kind'] == 'cabin_exit'], [2, 1])
        self.assertEqual([s['floor'] for s in steps if s['kind'] == 'board'], [1, 2])
        self.assertEqual([s['landing_key'] for s in steps if s['kind'] == 'cabin_exit'], ['upstairs', 'ground'])

    def test_reverse_input_order_does_not_reverse_handoffs(self):
        job = sample_job()
        job['stops'].reverse()
        job = p.validate_job(job)
        plan = p.plan_delivery(job)
        self.assertEqual([s['key'] for s in plan['steps'] if s['kind'] == 'move'],
                         ['pickup', 'ground', 'hall', 'club', 'upstairs', 'return'])
        self.assertEqual(list(plan['handoff_ids'].keys()), ['hall', 'club'])

    def test_configurable_pickup_but_keeps_supplied_lift_and_corridor(self):
        job = sample_job()
        job['waypoints']['pickup']['x'] = 2.6
        self.assertEqual(p.plan_delivery(p.validate_job(job))['steps'][-1]['point']['x'], 2.6)
        job['waypoints']['ground']['x'] = 5.0
        with self.assertRaises(p.JobError):
            p.validate_job(job)

    def test_all_orders_deferred_with_no_remaining_weight(self):
        job = sample_job()
        job['capacity'] = 2
        job['orders'] = [dict(job['orders'][1], weight=3), dict(job['orders'][3], weight=4)]
        plan = p.plan_delivery(p.validate_job(job))
        self.assertEqual(plan['packed_ids'], [])
        self.assertEqual(plan['deferred_ids'], ['B1', 'B2'])
        report = json.loads(p.serialize_report(job, plan))
        self.assertEqual([s['order_ids'] for s in report['stops']], [[], []])
        self.assertEqual(report['pending_handoffs'], [])

    def test_failed_handoff_never_reports_a_receipt(self):
        job = p.validate_job(sample_job())
        plan = p.plan_delivery(job)
        report = json.loads(p.serialize_report(job, plan, pending_handoffs=plan['packed_ids']))
        self.assertEqual(report['pending_handoffs'], ['B1', 'B2', 'A3'])
        self.assertEqual(report['deferred_ids'], ['A1', 'A2', 'B3'])
        self.assertEqual(set(report['pending_handoffs']) & set(report['deferred_ids']), set())

    def test_reordered_or_duplicated_stop_route_is_rejected(self):
        job = p.validate_job(sample_job())
        steps = p.plan_delivery(job)['steps']
        for change in ('drop', 'dup', 'swap_stops', 'cabin_skip', 'lift_before_board', 'no_upper_landing', 'return_wrong_pose'):
            changed = copy.deepcopy(steps)
            if change == 'drop':
                del changed[5]
            elif change == 'dup':
                changed.insert(5, copy.deepcopy(changed[4]))
            elif change == 'swap_stops':
                changed[4], changed[5] = changed[5], changed[4]
            elif change == 'cabin_skip':
                changed.pop(3)
            elif change == 'lift_before_board':
                changed[2], changed[3] = changed[3], changed[2]
            elif change == 'no_upper_landing':
                del changed[-4]
            else:
                changed[-1]['point']['x'] = 2.0
            self.assertFalse(p.route_invariants_hold(job, changed), change)


class ValidationTests(unittest.TestCase):
    def assertInvalid(self, mutate):
        job = sample_job()
        mutate(job)
        with self.assertRaises(p.JobError):
            p.validate_job(job)

    def test_reject_bad_ids(self):
        for bad in ('', '  hall', 'hall ', 5, None):
            self.assertInvalid(lambda job, bad=bad: job['orders'][0].update(id=bad))
        self.assertInvalid(lambda job: job['orders'][1].update(id=job['orders'][0]['id']))
        self.assertInvalid(lambda job: job.update(id=' '))
        self.assertInvalid(lambda job: job['stops'][0].update(id='cabin'))

    def test_reject_bad_weights(self):
        for bad in (0, -1, 2.5, True, '2', None):
            self.assertInvalid(lambda job, bad=bad: job['orders'][0].update(weight=bad))

    def test_reject_bad_capacity_and_priorities(self):
        for bad in (0, -2, True, 2.0, None):
            self.assertInvalid(lambda job, bad=bad: job.update(capacity=bad))
        for bad in (True, 0.5, '5', None, float('nan')):
            self.assertInvalid(lambda job, bad=bad: job['orders'][0].update(priority=bad))

    def test_reject_unknown_stop_and_empty_orders(self):
        self.assertInvalid(lambda job: job['orders'][0].update(stop='attic'))
        self.assertInvalid(lambda job: job.update(orders=[]))

    def test_reject_bad_schema_and_extra_fields(self):
        for bad in (2, True, None):
            self.assertInvalid(lambda job, bad=bad: job.update(schema_version=bad))
        self.assertInvalid(lambda job: job.update(extra=1))
        self.assertInvalid(lambda job: job['orders'][0].update(extra=1))
        self.assertInvalid(lambda job: job['orders'][0].pop('stop'))

    def test_reject_duplicate_points_and_noncorridor_stops(self):
        self.assertInvalid(lambda job: job['stops'][1].update(point={'x': 4.0, 'y': 0.0}))
        self.assertInvalid(lambda job: job['stops'][1].update(point={'x': 4.0, 'y': 0.005}))
        self.assertInvalid(lambda job: job['stops'][1].update(point={'x': 3.0, 'y': 0.2}))
        self.assertInvalid(lambda job: job['stops'][1].update(point={'x': 4.3, 'y': 0}))
        self.assertInvalid(lambda job: job['stops'][1].update(id='hall'))
        self.assertInvalid(lambda job: job['stops'].append(copy.deepcopy(job['stops'][0])))
        self.assertInvalid(lambda job: job.update(stops=[]))

    def test_reject_bad_lift_landing_and_nonfinite_coordinates(self):
        for bad in (float('nan'), float('inf'), True, '4.6'):
            self.assertInvalid(lambda job, bad=bad: job['waypoints']['ground'].update(x=bad))
        self.assertInvalid(lambda job: job['waypoints']['ground'].update(floor=2))
        self.assertInvalid(lambda job: job['waypoints']['cabin']['ground'].update(x=6.3))
        self.assertInvalid(lambda job: job['waypoints']['cabin'].pop('upstairs'))
        self.assertInvalid(lambda job: job['waypoints']['pickup'].update(y=0.2))
        self.assertInvalid(lambda job: job['waypoints'].pop('ground'))
        self.assertInvalid(lambda job: job.update(upper_floor=3))

    def test_wrong_types_do_not_pass_silently(self):
        for value in (None, [], 'orders', 42):
            self.assertInvalid(lambda job, value=value: job.update(orders=value))
        for value in (None, [], 'stops'):
            self.assertInvalid(lambda job, value=value: job.update(stops=value))
        for value in (None, [], 'point'):
            self.assertInvalid(lambda job, value=value: job['stops'][0].update(point=value))


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.job = p.validate_job(sample_job())

    def test_pose_tolerance_is_inclusive_and_bounded(self):
        self.assertTrue(p.position_confirmed(self.job, {'ok': True, 'frame_id': 'map', 'x': 3.359, 'y': 0}, key='pickup', floor=1))
        self.assertFalse(p.position_confirmed(self.job, {'ok': True, 'frame_id': 'map', 'x': 3.361, 'y': 0}, key='pickup', floor=1))
        self.assertTrue(p.position_confirmed(self.job, {'ok': True, 'frame_id': 'map', 'x': 3.12, 'y': 0.12}, key='pickup', floor=1))

    def test_pose_rejects_floor_frame_status_and_nonfinite_samples(self):
        pose = {'ok': True, 'frame_id': 'map', 'x': 3.0, 'y': 0}
        for floor in (1, 0, True, None):
            self.assertFalse(p.position_confirmed(self.job, pose, key='club', floor=floor))
        for change in ({'ok': False}, {'frame_id': 'odom'}, {'x': float('nan')}, {'x': float('inf')}, {'x': True}):
            self.assertFalse(p.position_confirmed(self.job, dict(pose, **change), key='club', floor=2))
        self.assertFalse(p.position_confirmed(self.job, None, key='club', floor=2))

    def test_stop_must_be_at_its_own_point(self):
        for x, floor, expected in ((3.0, 2, True), (4.0, 2, False), (3.0, 1, False), (3.0, 0, False), (3.0, True, False), (3.0, None, False)):
            self.assertEqual(expected, p.position_confirmed(self.job, {'ok': True, 'frame_id': 'map', 'x': x, 'y': 0}, key='club', floor=floor))

    def test_cabin_checks_both_floors_and_both_axes(self):
        for floor in (1, 2):
            self.assertTrue(p.position_confirmed(self.job, {'ok': True, 'frame_id': 'map', 'x': 6.6, 'y': 0}, key='cabin', floor=floor))
            for change in ({'x': 6.42}, {'y': 0.18}, {'ok': False}, {'frame_id': 'odom'}, {'x': float('nan')}):
                self.assertFalse(p.position_confirmed(self.job, dict({'ok': True, 'frame_id': 'map', 'x': 6.6, 'y': 0}, **change), key='cabin', floor=floor))
        for floor in (0, 3, True, None):
            self.assertFalse(p.position_confirmed(self.job, {'ok': True, 'frame_id': 'map', 'x': 6.6, 'y': 0}, key='cabin', floor=floor))

    def test_lift_needs_target_floor_stopped_and_open(self):
        safe = SimpleNamespace(output=SimpleNamespace(floor=2, moving=False, door='open'))
        self.assertTrue(p.safe_lift_state(safe, 2))
        self.assertFalse(p.safe_lift_state(safe, 1))
        for change in ({'floor': 1}, {'moving': True}, {'moving': None}, {'door': 'closed'}, {'door': 'closing'}):
            self.assertFalse(p.safe_lift_state(SimpleNamespace(output=SimpleNamespace(**dict(vars(safe.output), **change))), 2))
        for bad in (None, {}, {'output': []}, {'output': {}}):
            self.assertFalse(p.safe_lift_state(bad, 2))


if __name__ == '__main__':
    unittest.main()
