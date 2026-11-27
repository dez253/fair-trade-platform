SET standard_conforming_strings = on;
INSERT INTO public.traceability_traceevent (id, event_type, occurred_at, description, location, created_at, batch_id, recorded_by_id) VALUES
('1', 'HARVESTED', '2026-11-11 12:00:00+03', 'Harvested in the field.', 'Nagojje, Mukono', '2026-11-14 16:07:17.667425+03', '1', '7'),
('2', 'INSPECTED', '2026-11-12 12:00:00+03', 'Graded and inspected by the cooperative officer.', 'Kajjansi, Mukono', '2026-11-14 16:07:17.690256+03', '1', '1'),
('3', 'PACKED', '2026-11-13 12:00:00+03', 'Bagged, tagged and stored before dispatch.', 'Kajjansi, Mukono', '2026-11-14 16:07:17.694254+03', '1', '1'),
('4', 'LISTED', '2026-11-14 12:00:00+03', 'Offered on the FairTradeUG marketplace.', 'Kajjansi, Mukono', '2026-11-14 16:07:17.700852+03', '1', '1'),
('5', 'DISPATCHED', '2026-11-14 14:56:45.457224+03', 'Handed to transport for delivery to the buyer.', 'Kajjansi, Mukono', '2026-11-14 16:07:17.709031+03', '1', '1'),
('6', 'HARVESTED', '2026-11-13 12:00:00+03', 'Harvested in the field.', 'Kako, Masaka', '2026-11-14 16:07:17.787342+03', '2', '11'),
('7', 'INSPECTED', '2026-11-14 12:00:00+03', 'Graded and inspected by the cooperative officer.', 'Kako, Masaka', '2026-11-14 16:07:17.803215+03', '2', '4'),
('8', 'PACKED', '2026-11-14 16:07:17.806909+03', 'Bagged, tagged and stored before dispatch.', 'Kako, Masaka', '2026-11-14 16:07:17.807455+03', '2', '4'),
('9', 'LISTED', '2026-11-14 16:07:17.810296+03', 'Offered on the FairTradeUG marketplace.', 'Kako, Masaka', '2026-11-14 16:07:17.810827+03', '2', '4'),
('10', 'DISPATCHED', '2026-11-14 14:56:45.54805+03', 'Handed to transport for delivery to the buyer.', 'Kako, Masaka', '2026-11-14 16:07:17.822655+03', '2', '4'),
('11', 'RECEIVED', '2026-11-14 14:56:45.552666+03', 'Received and checked by the buyer.', 'Kako, Masaka', '2026-11-14 16:07:17.82588+03', '2', '4'),
('12', 'HARVESTED', '2026-11-11 12:00:00+03', 'Harvested in the field.', 'Kikandwa, Luwero', '2026-11-14 16:07:17.884224+03', '3', '14'),
('13', 'INSPECTED', '2026-11-12 12:00:00+03', 'Graded and inspected by the cooperative officer.', 'Luweero Town Council, Luwero', '2026-11-14 16:07:17.897862+03', '3', '5'),
('14', 'PACKED', '2026-11-13 12:00:00+03', 'Bagged, tagged and stored before dispatch.', 'Luweero Town Council, Luwero', '2026-11-14 16:07:17.902705+03', '3', '5'),
('15', 'LISTED', '2026-11-14 12:00:00+03', 'Offered on the FairTradeUG marketplace.', 'Luweero Town Council, Luwero', '2026-11-14 16:07:17.906356+03', '3', '5');
SELECT pg_catalog.setval('public.accounts_loginattempt_id_seq', 17, true);
SELECT pg_catalog.setval('public.accounts_user_groups_id_seq', 1, false);
SELECT pg_catalog.setval('public.accounts_user_id_seq', 16, true);
SELECT pg_catalog.setval('public.accounts_user_user_permissions_id_seq', 1, false);
SELECT pg_catalog.setval('public.auth_group_id_seq', 1, false);
SELECT pg_catalog.setval('public.auth_group_permissions_id_seq', 1, false);
SELECT pg_catalog.setval('public.auth_permission_id_seq', 96, true);
SELECT pg_catalog.setval('public.commodities_commodity_id_seq', 12, true);
SELECT pg_catalog.setval('public.commodities_unit_id_seq', 5, true);
SELECT pg_catalog.setval('public.cooperatives_cooperative_id_seq', 5, true);
SELECT pg_catalog.setval('public.cooperatives_cooperativemembership_id_seq', 8, true);
