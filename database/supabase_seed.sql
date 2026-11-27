--
-- PostgreSQL database dump
--


-- Dumped from database version 18.7
-- Dumped by pg_dump version 18.6 (Ubuntu 18.6-0ubuntu0.26.04.1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Data for Name: accounts_loginattempt; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.accounts_loginattempt (id, identifier, ip_address, successful, created_at) FROM stdin;
9	grace_nakato	127.0.0.1	t	2026-11-15 04:55:06.318143+03
10	peter_muwonge	127.0.0.1	t	2026-11-15 04:55:07.986124+03
11	dez253	127.0.0.1	t	2026-11-17 13:56:31.489597+03
12	peter_muwonge	127.0.0.1	t	2026-11-17 14:00:44.61715+03
13	peter_muwonge	127.0.0.1	t	2026-11-17 14:05:43.421936+03
14	dez253	127.0.0.1	t	2026-11-17 14:05:57.661978+03
15	admin_ftug	127.0.0.1	t	2026-11-25 16:24:39.616627+03
16	buyer_kampala	127.0.0.1	t	2026-11-25 16:27:55.979691+03
17	grace_nakato	127.0.0.1	t	2026-11-27 13:19:39.657249+03
\.


--
-- Data for Name: accounts_user; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.accounts_user (id, password, last_login, is_superuser, username, first_name, last_name, is_staff, is_active, date_joined, role, email, phone_number, is_verified, created_at, updated_at) FROM stdin;
2	pbkdf2_sha256$1000000$aSinJ1gRqFnGCWhxnzNpMD$MrH+zPrJ50DdG2SqtgR/c+dIXf4rDcroF7SgA9BPqOM=	\N	f	officer_kiira	Robert	Ssekaletonde	f	t	2026-11-14 01:07:59.53978+03	OFFICER	officer_kiira@demo.ftug.test		t	2026-11-14 01:07:59.540001+03	2026-11-14 01:07:59.540009+03
3	pbkdf2_sha256$1000000$TaDLnE7ayFRK9C7ORZIwBc$aD3mPxTusXOAVTdzQdficsfA6ipHOffnMaLYFtGDzDs=	\N	f	officer_kayunga	Florence	Nakiganda	f	t	2026-11-14 01:08:00.639004+03	OFFICER	officer_kayunga@demo.ftug.test		t	2026-11-14 01:08:00.639277+03	2026-11-14 01:08:00.639288+03
4	pbkdf2_sha256$1000000$SxZqVot2Ium41rFs1atil9$rR/4423v5wVImS5vqN5JgwFliaU9KleB6MqkYPTw474=	\N	f	officer_masaka	Joseph	Bbale	f	t	2026-11-14 01:08:01.923146+03	OFFICER	officer_masaka@demo.ftug.test		t	2026-11-14 01:08:01.923413+03	2026-11-14 01:08:01.923423+03
5	pbkdf2_sha256$1000000$Ka7rdSR0WTANHxaSQmuU8h$zqN8UY10qiW2pNbTFcn93a9GHzWRN8y0OyK5LguA7PY=	\N	f	officer_luwero	Christine	Aciro	f	t	2026-11-14 01:08:03.389986+03	OFFICER	officer_luwero@demo.ftug.test		t	2026-11-14 01:08:03.390489+03	2026-11-14 01:08:03.390508+03
7	pbkdf2_sha256$1000000$DREPtoxxdS8LhDxvJY7eBt$B27ucXqieNI5FPhtAgGQgQecFmNpfoDWBbuHoMzod7I=	2026-11-27 13:19:39.868516+03	f	grace_nakato	Grace	Nakato	f	t	2026-11-14 01:08:06.289954+03	FARMER	grace_nakato@demo.ftug.test		t	2026-11-14 01:08:06.290207+03	2026-11-14 01:08:06.290216+03
9	pbkdf2_sha256$1000000$5pZWe8TyoQFv3ACI3DogAE$rqqUej9/HUilJVnI1hemES3MFRnE29GF6uEzCFBxvsQ=	\N	f	sarah_nabirye	Sarah	Nabirye	f	t	2026-11-14 01:08:08.139099+03	FARMER	sarah_nabirye@demo.ftug.test		t	2026-11-14 01:08:08.13945+03	2026-11-14 01:08:08.139463+03
11	pbkdf2_sha256$1000000$GmpXBImfRt67i19bgqZoMG$80XW1MzaNTH+nzjZeCeeXVAeRDPr4ostuKYZzKafgXU=	\N	f	mary_auma	Mary	Auma	f	t	2026-11-14 01:08:10.412494+03	FARMER	mary_auma@demo.ftug.test		t	2026-11-14 01:08:10.412703+03	2026-11-14 01:08:10.412709+03
12	pbkdf2_sha256$1000000$I8azZmSOM3QVifGcXZuyGu$i0uABmD1YwS3iqHGpgLMW8h2IdOILQkpRP3Z5V+qit8=	\N	f	david_kiggundu	David	Kiggundu	f	t	2026-11-14 01:08:11.269244+03	FARMER	david_kiggundu@demo.ftug.test		t	2026-11-14 01:08:11.269626+03	2026-11-14 01:08:11.26964+03
13	pbkdf2_sha256$1000000$cyuisumf9DcaiMX7z53iXJ$f+kU5xNE9Lilk7Mbcax5pfOJ9kGPiABHTwQCAZLenM0=	\N	f	esther_namutebi	Esther	Namutebi	f	t	2026-11-14 01:08:13.536652+03	FARMER	esther_namutebi@demo.ftug.test		t	2026-11-14 01:08:13.536937+03	2026-11-14 01:08:13.536946+03
14	pbkdf2_sha256$1000000$cCYGylOMRugkBnrVEYacnA$zaO4hbnimaU2cSsx8TKVLtjxh4nZ01GuLw+aYYWeGHA=	\N	f	samuel_ssekandi	Samuel	Ssekandi	f	t	2026-11-14 01:08:14.731149+03	FARMER	samuel_ssekandi@demo.ftug.test		t	2026-11-14 01:08:14.731404+03	2026-11-14 01:08:14.731412+03
1	pbkdf2_sha256$1000000$A92e55hZOjjixX6jjdP7VT$UKIkLVnf1rQOUCn7ugYOnsTnLw585J2YUJUyUKL2ago=	2026-11-15 04:53:05.541236+03	f	officer_mukono	Agnes	Kyomuhendo	f	t	2026-11-14 01:07:58.542842+03	OFFICER	officer_mukono@demo.ftug.test		t	2026-11-14 01:07:58.543386+03	2026-11-14 01:07:58.5434+03
10	pbkdf2_sha256$1000000$2gf5kQmJHkXBtLsWXhZUkl$32mrQKOW/pJqMKrFzolavyPrsnAqmH9iY3B8rWL34qk=	2026-11-14 15:34:15.171348+03	f	john_okello	John	Okello	f	t	2026-11-14 01:08:09.370369+03	FARMER	john_okello@demo.ftug.test		t	2026-11-14 01:08:09.370755+03	2026-11-14 01:08:09.370765+03
8	pbkdf2_sha256$1000000$CXAoUjgrZ8R1FtAQSmSSwN$5Rc4h344zSb3m5qW9qVbZeqD5tlb7+R+sZVAKaNMDCE=	2026-11-17 14:05:43.71759+03	f	peter_muwonge	Peter	Muwonge	f	t	2026-11-14 01:08:07.127014+03	FARMER	peter_muwonge@demo.ftug.test		t	2026-11-14 01:08:07.127232+03	2026-11-14 01:08:07.127238+03
16	pbkdf2_sha256$1000000$sE2HoN8BbADXxraDsH0IOp$vc57QtWlW8/wPk4sXE5ljXJHnfxUfV7zGmbos45MmjA=	2026-11-17 14:05:57.667833+03	f	dez253	ocen	deo	f	t	2026-11-17 13:56:22.228727+03	BUYER	ocendeo25@gmail.com	0776581294	t	2026-11-17 13:56:22.765871+03	2026-11-17 13:56:28.930817+03
15	pbkdf2_sha256$1000000$sppLYKr7tRtEjv4Sxk44mX$qabczt0A3YM3HQObap03REff1iYPo+lV/pO5sAoGyAA=	2026-11-25 16:24:39.684696+03	t	admin_ftug			t	t	2026-11-15 00:40:18.07083+03	ADMIN	admin@fairtradeug.test		t	2026-11-15 00:40:18.07156+03	2026-11-15 00:40:18.071575+03
6	pbkdf2_sha256$1000000$2PZeQ25j8FtRm1MrhBSjCn$Q9LWOekb8aPdflwQVGWr1HPVhyInEZ7STRuniTNmgWQ=	2026-11-25 16:27:56.153109+03	f	buyer_kampala	Ronald	Ssemakula	f	t	2026-11-14 01:08:05.165493+03	BUYER	buyer_kampala@demo.ftug.test		t	2026-11-14 01:08:05.166476+03	2026-11-14 01:08:05.166521+03
\.


--
-- Data for Name: auth_group; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.auth_group (id, name) FROM stdin;
\.


--
-- Data for Name: accounts_user_groups; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.accounts_user_groups (id, user_id, group_id) FROM stdin;
\.


--
-- Data for Name: django_content_type; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.django_content_type (id, app_label, model) FROM stdin;
1	admin	logentry
2	auth	permission
3	auth	group
4	contenttypes	contenttype
5	sessions	session
6	accounts	user
7	commodities	commodity
8	commodities	unit
9	farmers	farmer
10	cooperatives	cooperativeofficer
11	cooperatives	cooperativemembership
12	cooperatives	cooperative
13	marketplace	producelisting
14	market_intel	forecast
15	market_intel	pricerecord
16	orders	order
17	orders	delivery
18	orders	payment
19	traceability	tracebatch
20	traceability	traceevent
21	notifications	notification
22	disputes	dispute
23	reviews	review
24	accounts	loginattempt
\.


--
-- Data for Name: auth_permission; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.auth_permission (id, name, content_type_id, codename) FROM stdin;
1	Can add log entry	1	add_logentry
2	Can change log entry	1	change_logentry
3	Can delete log entry	1	delete_logentry
4	Can view log entry	1	view_logentry
5	Can add permission	2	add_permission
6	Can change permission	2	change_permission
7	Can delete permission	2	delete_permission
8	Can view permission	2	view_permission
9	Can add group	3	add_group
10	Can change group	3	change_group
11	Can delete group	3	delete_group
12	Can view group	3	view_group
13	Can add content type	4	add_contenttype
14	Can change content type	4	change_contenttype
15	Can delete content type	4	delete_contenttype
16	Can view content type	4	view_contenttype
17	Can add session	5	add_session
18	Can change session	5	change_session
19	Can delete session	5	delete_session
20	Can view session	5	view_session
21	Can add user	6	add_user
22	Can change user	6	change_user
23	Can delete user	6	delete_user
24	Can view user	6	view_user
25	Can add commodity	7	add_commodity
26	Can change commodity	7	change_commodity
27	Can delete commodity	7	delete_commodity
28	Can view commodity	7	view_commodity
29	Can add unit	8	add_unit
30	Can change unit	8	change_unit
31	Can delete unit	8	delete_unit
32	Can view unit	8	view_unit
33	Can add farmer	9	add_farmer
34	Can change farmer	9	change_farmer
35	Can delete farmer	9	delete_farmer
36	Can view farmer	9	view_farmer
37	Can add cooperative officer	10	add_cooperativeofficer
38	Can change cooperative officer	10	change_cooperativeofficer
39	Can delete cooperative officer	10	delete_cooperativeofficer
40	Can view cooperative officer	10	view_cooperativeofficer
41	Can add cooperative membership	11	add_cooperativemembership
42	Can change cooperative membership	11	change_cooperativemembership
43	Can delete cooperative membership	11	delete_cooperativemembership
44	Can view cooperative membership	11	view_cooperativemembership
45	Can add cooperative	12	add_cooperative
46	Can change cooperative	12	change_cooperative
47	Can delete cooperative	12	delete_cooperative
48	Can view cooperative	12	view_cooperative
49	Can add produce listing	13	add_producelisting
50	Can change produce listing	13	change_producelisting
51	Can delete produce listing	13	delete_producelisting
52	Can view produce listing	13	view_producelisting
53	Can add forecast	14	add_forecast
54	Can change forecast	14	change_forecast
55	Can delete forecast	14	delete_forecast
56	Can view forecast	14	view_forecast
57	Can add price record	15	add_pricerecord
58	Can change price record	15	change_pricerecord
59	Can delete price record	15	delete_pricerecord
60	Can view price record	15	view_pricerecord
61	Can add order	16	add_order
62	Can change order	16	change_order
63	Can delete order	16	delete_order
64	Can view order	16	view_order
65	Can add delivery	17	add_delivery
66	Can change delivery	17	change_delivery
67	Can delete delivery	17	delete_delivery
68	Can view delivery	17	view_delivery
69	Can add payment	18	add_payment
70	Can change payment	18	change_payment
71	Can delete payment	18	delete_payment
72	Can view payment	18	view_payment
73	Can add trace batch	19	add_tracebatch
74	Can change trace batch	19	change_tracebatch
75	Can delete trace batch	19	delete_tracebatch
76	Can view trace batch	19	view_tracebatch
77	Can add trace event	20	add_traceevent
78	Can change trace event	20	change_traceevent
79	Can delete trace event	20	delete_traceevent
80	Can view trace event	20	view_traceevent
81	Can add notification	21	add_notification
82	Can change notification	21	change_notification
83	Can delete notification	21	delete_notification
84	Can view notification	21	view_notification
85	Can add dispute	22	add_dispute
86	Can change dispute	22	change_dispute
87	Can delete dispute	22	delete_dispute
88	Can view dispute	22	view_dispute
89	Can add review	23	add_review
90	Can change review	23	change_review
91	Can delete review	23	delete_review
92	Can view review	23	view_review
93	Can add login attempt	24	add_loginattempt
94	Can change login attempt	24	change_loginattempt
95	Can delete login attempt	24	delete_loginattempt
96	Can view login attempt	24	view_loginattempt
\.


--
-- Data for Name: accounts_user_user_permissions; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.accounts_user_user_permissions (id, user_id, permission_id) FROM stdin;
\.


--
-- Data for Name: auth_group_permissions; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.auth_group_permissions (id, group_id, permission_id) FROM stdin;
\.


--
-- Data for Name: commodities_unit; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.commodities_unit (id, name, symbol) FROM stdin;
1	Kilogram	kg
2	Bag	bag
3	Bunch	bunch
4	Piece	piece
5	Litre	L
\.


--
-- Data for Name: commodities_commodity; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.commodities_commodity (id, name, slug, category, description, is_active, created_at, updated_at, default_unit_id) FROM stdin;
1	Maize	maize	CEREALS	Dry maize grain, common in central Uganda.	t	2026-11-14 01:07:58.342318+03	2026-11-14 01:07:58.342676+03	1
2	Beans	beans	LEGUMES	Bean grain, local and improved varieties.	t	2026-11-14 01:07:58.358649+03	2026-11-14 01:07:58.35867+03	1
3	Millet	millet	CEREALS	Pearl millet and finger millet grain.	t	2026-11-14 01:07:58.369998+03	2026-11-14 01:07:58.370021+03	1
4	Coffee Arabica	coffee-arabica	CASH_CROPS	Arabica coffee parchment and beans.	t	2026-11-14 01:07:58.383421+03	2026-11-14 01:07:58.38344+03	1
5	Coffee Robusta	coffee-robusta	CASH_CROPS	Robusta coffee beans, a major Uganda export crop.	t	2026-11-14 01:07:58.392169+03	2026-11-14 01:07:58.392207+03	1
6	Sim Sim (Sesame)	sim-sim-sesame	CASH_CROPS	Sesame seed for oil and food use.	t	2026-11-14 01:07:58.40751+03	2026-11-14 01:07:58.40753+03	1
7	Groundnuts	groundnuts	LEGUMES	Shelled and unshelled groundnuts.	t	2026-11-14 01:07:58.41895+03	2026-11-14 01:07:58.41897+03	1
8	Matooke	matooke	FRUITS_VEG	Cooking green bananas, a staple crop.	t	2026-11-14 01:07:58.433029+03	2026-11-14 01:07:58.433051+03	3
9	Cassava	cassava	ROOTS	Fresh cassava tubers and chips.	t	2026-11-14 01:07:58.444325+03	2026-11-14 01:07:58.444348+03	1
10	Irish Potatoes	irish-potatoes	ROOTS	Fresh Irish potatoes from highland farms.	t	2026-11-14 01:07:58.453928+03	2026-11-14 01:07:58.453958+03	1
11	Sunflower	sunflower	CASH_CROPS	Sunflower seed for oil pressing.	t	2026-11-14 01:07:58.465371+03	2026-11-14 01:07:58.465392+03	1
12	Onions	onions	FRUITS_VEG	Red and white bulb onions.	t	2026-11-14 01:07:58.481632+03	2026-11-14 01:07:58.481651+03	1
\.


--
-- Data for Name: cooperatives_cooperative; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.cooperatives_cooperative (id, name, registration_number, district, sub_county, phone, email, description, is_active, created_at, updated_at) FROM stdin;
1	Mukono Fresh Produce Cooperative Society	DEMO-COOP-001	Mukono	Kajjansi			A cooperative of smallholder farmers trading maize, beans and vegetables in Mukono district. Focus on fair pricing and quality grading for market access.	t	2026-11-14 01:07:58.49658+03	2026-11-14 01:07:58.496604+03
2	Kiira Coffee Growers Association	DEMO-COOP-002	Kiira	Naguru			Coffee growers organising washing, drying and cooperative marketing of Arabica and Robusta coffee.	t	2026-11-14 01:07:58.505063+03	2026-11-14 01:07:58.505083+03
3	Kayunga Maize Producers Group	DEMO-COOP-003	Kayunga	Kayunga Town Council			Maize producers pooling harvests for bulk sale and shared drying infrastructure.	t	2026-11-14 01:07:58.516703+03	2026-11-14 01:07:58.516726+03
4	Masaka Matooke Growers Union	DEMO-COOP-004	Masaka	Kako			Matooke and banana growers coordinating transport and buyer linkages to urban markets.	t	2026-11-14 01:07:58.524502+03	2026-11-14 01:07:58.524522+03
5	Luwero Legumes & Oil Seeds Cooperative	DEMO-COOP-005	Luwero	Luweero Town Council			Farmers growing beans, groundnuts, sunflower and sesame with shared storage and grading services.	t	2026-11-14 01:07:58.533312+03	2026-11-14 01:07:58.533348+03
\.


--
-- Data for Name: farmers_farmer; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.farmers_farmer (id, district, sub_county, parish, land_size_acres, created_at, updated_at, user_id) FROM stdin;
1	Mukono	Kajjansi	Nagojje	3.50	2026-11-14 01:08:07.090539+03	2026-11-14 01:08:07.09056+03	7
2	Mukono	Wakisi	Wakisi	3.50	2026-11-14 01:08:08.107579+03	2026-11-14 01:08:08.107599+03	8
3	Kayunga	Kayunga Town Council	Bbaale	3.50	2026-11-14 01:08:09.338624+03	2026-11-14 01:08:09.338649+03	9
4	Luweero	Luweero Town Council	Luweero	3.50	2026-11-14 01:08:10.388539+03	2026-11-14 01:08:10.388554+03	10
5	Masaka	Kako	Kako	3.50	2026-11-14 01:08:11.239771+03	2026-11-14 01:08:11.239791+03	11
6	Kiira	Naguru	Naguru	3.50	2026-11-14 01:08:13.501886+03	2026-11-14 01:08:13.501911+03	12
7	Masaka	Kako	Nnyongo	3.50	2026-11-14 01:08:14.707208+03	2026-11-14 01:08:14.707221+03	13
8	Luwero	Luweero Town Council	Kikandwa	3.50	2026-11-14 01:08:15.66992+03	2026-11-14 01:08:15.669944+03	14
\.


--
-- Data for Name: cooperatives_cooperativemembership; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.cooperatives_cooperativemembership (id, status, requested_at, decided_at, notes, cooperative_id, decided_by_id, farmer_id) FROM stdin;
1	ACTIVE	2026-11-14 01:08:07.102546+03	2026-11-14 01:08:07.098312+03		1	\N	1
2	ACTIVE	2026-11-14 01:08:08.115473+03	2026-11-14 01:08:08.112233+03		1	\N	2
3	ACTIVE	2026-11-14 01:08:09.347706+03	2026-11-14 01:08:09.343294+03		3	\N	3
4	ACTIVE	2026-11-14 01:08:10.397388+03	2026-11-14 01:08:10.393814+03		5	\N	4
5	ACTIVE	2026-11-14 01:08:11.248308+03	2026-11-14 01:08:11.24354+03		4	\N	5
6	ACTIVE	2026-11-14 01:08:13.511852+03	2026-11-14 01:08:13.508256+03		2	\N	6
7	PENDING	2026-11-14 01:08:14.715039+03	\N		4	\N	7
8	ACTIVE	2026-11-14 01:08:15.679465+03	2026-11-14 01:08:15.674183+03		5	\N	8
\.


--
-- Data for Name: cooperatives_cooperativeofficer; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.cooperatives_cooperativeofficer (id, title, created_at, cooperative_id, user_id) FROM stdin;
1	Cooperative Officer	2026-11-14 01:07:59.53294+03	1	1
2	Cooperative Officer	2026-11-14 01:08:00.63109+03	2	2
3	Cooperative Officer	2026-11-14 01:08:01.91512+03	3	3
4	Cooperative Officer	2026-11-14 01:08:03.361179+03	4	4
5	Cooperative Officer	2026-11-14 01:08:05.156104+03	5	5
\.


--
-- Data for Name: marketplace_producelisting; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.marketplace_producelisting (id, quantity_available, price_per_unit, quality_grade, harvest_date, available_until, description, image, status, reviewed_at, review_notes, created_at, updated_at, commodity_id, cooperative_id, farmer_id, reviewed_by_id, unit_id) FROM stdin;
4	200.00	5500	A	2026-11-11	2026-12-07	Rosecoco beans, hand-picked and double-sorted.		APPROVED	2026-11-14 01:08:15.799554+03		2026-11-14 01:08:15.795611+03	2026-11-14 01:08:15.795634+03	2	1	1	\N	1
5	150.00	5200	B	2026-11-09	2026-12-05	Local beans from Luweero, well dried in the sun.		APPROVED	2026-11-14 01:08:15.825333+03		2026-11-14 01:08:15.821413+03	2026-11-14 01:08:15.821431+03	2	5	4	\N	1
6	80.00	9000	A	2026-11-08	2026-11-30	Shelled groundnuts, no aflatoxin signs, from Kikandwa.		APPROVED	2026-11-14 01:08:15.848525+03		2026-11-14 01:08:15.842708+03	2026-11-14 01:08:15.842731+03	7	5	4	\N	1
7	120.00	18000	A	2026-11-05	2026-12-25	Arabica parchment coffee, raised-bed dried, carefully sorted.		APPROVED	2026-11-14 01:08:15.866992+03		2026-11-14 01:08:15.863391+03	2026-11-14 01:08:15.86341+03	4	2	6	\N	1
8	250.00	9500	B	2026-11-07	2026-12-20	Robusta coffee beans, ready for pulping.		APPROVED	2026-11-14 01:08:15.902731+03		2026-11-14 01:08:15.898063+03	2026-11-14 01:08:15.898088+03	5	2	6	\N	1
9	40.00	7000	A	2026-11-14	2026-11-25	Fresh matooke bunches from Kako, harvested this week.		APPROVED	2026-11-14 01:08:15.929244+03		2026-11-14 01:08:15.922796+03	2026-11-14 14:56:45.525042+03	8	4	5	\N	3
10	45.00	6500	B	2026-11-13	2026-11-23	Matooke bunches, grade B, firm and green.		APPROVED	2026-11-14 01:08:15.949162+03		2026-11-14 01:08:15.944827+03	2026-11-14 01:08:15.944845+03	8	\N	7	\N	3
11	100.00	5400	A	2026-11-12	2026-12-13	N26 beans, premium sorting, from Kikandwa farms.		APPROVED	2026-11-14 01:08:15.972028+03		2026-11-14 01:08:15.967424+03	2026-11-14 01:08:15.967442+03	2	5	8	\N	1
13	180.00	3200	B	2026-11-11	2026-12-06	Pearl millet grain, recently threshed.		PENDING	\N		2026-11-14 01:08:16.012651+03	2026-11-14 01:08:16.012677+03	3	3	3	\N	1
14	90.00	4800	A	2026-11-13	2026-11-29	Red bulb onions, cured and graded.		PENDING	\N		2026-11-14 01:08:16.035114+03	2026-11-14 01:08:16.035214+03	12	1	1	\N	1
15	250.00	900	C	2026-11-14	2026-11-20	Fresh cassava tubers from Nnyongo.		REJECTED	2026-11-14 01:08:16.060344+03	Quantity does not match supporting photos — please reweigh and resubmit.	2026-11-14 01:08:16.055265+03	2026-11-14 01:08:16.055286+03	9	\N	7	\N	1
16	30.00	7500	A	2026-11-09	2026-11-27	Early matooke lot, sold to a Kampala buyer.		SOLD	\N		2026-11-14 01:08:16.08769+03	2026-11-14 01:08:16.08771+03	8	4	5	\N	3
17	50.00	9500	A	2026-10-06	2026-11-12	Old groundnuts listing, no longer available.		EXPIRED	\N		2026-11-14 01:08:16.106243+03	2026-11-14 01:08:16.106261+03	7	5	4	\N	1
12	0.00	2800	A	2026-11-06	2026-12-11	Sunflower seed for oil pressing, low moisture.		SOLD	2026-11-14 01:08:15.99402+03		2026-11-14 01:08:15.989308+03	2026-11-17 14:01:10.953396+03	11	1	2	\N	1
1	400.00	1200	A	2026-11-12	2026-12-10	Sun-dried maize grain, clean and sorted. Moisture below 13%. Available for bulk purchase from Kajjansi.		APPROVED	2026-11-14 01:08:15.73324+03		2026-11-14 01:08:15.722999+03	2026-11-14 14:56:45.389474+03	1	1	1	\N	1
2	300.00	1150	B	2026-11-10	2026-12-03	Maize grain from Wakisi. Dried on raised beds, sieved.		APPROVED	2026-11-14 01:08:15.755941+03		2026-11-14 01:08:15.75209+03	2026-11-14 01:08:15.752108+03	1	1	2	\N	1
3	800.00	1100	A	2026-11-13	2026-12-15	Large lot of Kayunga maize, uniform kernel size, ready for immediate collection.		APPROVED	2026-11-14 01:08:15.779227+03		2026-11-14 01:08:15.774122+03	2026-11-14 01:08:15.77414+03	1	3	3	\N	1
\.


--
-- Data for Name: orders_order; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.orders_order (id, order_number, quantity, unit_price, status, notes, decided_at, decision_notes, completed_at, created_at, updated_at, buyer_id, completed_by_id, decided_by_id, listing_id) FROM stdin;
1	DEMO-ORD-001	100.00	1200	ACCEPTED	Please deliver on Monday morning.	2026-11-14 14:56:45.397997+03		\N	2026-11-14 14:56:45.357032+03	2026-11-14 14:56:45.398772+03	6	\N	1	1
2	DEMO-ORD-002	50.00	5200	PENDING	Please deliver on Monday morning.	\N		\N	2026-11-14 14:56:45.478224+03	2026-11-14 14:56:45.47824+03	6	\N	\N	5
3	DEMO-ORD-003	20.00	7000	COMPLETED	Please deliver on Monday morning.	2026-11-14 14:56:45.527992+03		2026-11-14 14:56:45.56422+03	2026-11-14 14:56:45.510653+03	2026-11-14 14:56:45.564638+03	6	4	4	9
4	DEMO-ORD-004	100.00	1100	DECLINED	Please deliver on Monday morning.	2026-11-14 14:56:45.598191+03	Photos do not match the stated grade — please resubmit with fresh pictures.	\N	2026-11-14 14:56:45.588758+03	2026-11-14 14:56:45.598578+03	6	\N	3	3
5	DEMO-ORD-005	30.00	5400	CANCELLED	Please deliver on Monday morning.	2026-11-14 14:56:45.640704+03	Buyer cancelled before acceptance.	\N	2026-11-14 14:56:45.626659+03	2026-11-14 14:56:45.640931+03	6	\N	6	11
6	FT-261114-9FCAE5	50.00	2800	COMPLETED	Please deliver Tuesday morning.	2026-11-14 15:31:46.1144+03		2026-11-14 15:33:48.080836+03	2026-11-14 15:31:24.57325+03	2026-11-14 15:33:48.080955+03	6	1	1	12
7	FT-261117-FC2F5F	350.00	2800	ACCEPTED	nice	2026-11-17 14:01:10.958179+03		\N	2026-11-17 13:57:23.254027+03	2026-11-17 14:01:10.958473+03	16	\N	8	12
\.


--
-- Data for Name: disputes_dispute; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.disputes_dispute (id, category, description, status, resolution, resolved_at, created_at, updated_at, order_id, raised_by_id, resolved_by_id) FROM stdin;
1	QUANTITY	The dispatch note shows 95 kg against the 100 kg ordered. Please confirm the weight before I accept the delivery.	RESOLVED	Cooperative re-weighed at the weighbridge: 100 kg confirmed and the dispatch note corrected. The buyer will confirm the weight on receipt.	2026-11-15 01:08:45.269517+03	2026-11-15 01:08:45.255859+03	2026-11-15 01:08:45.269747+03	1	6	1
2	QUALITY	Maize arrived damp and smells of mould, not as graded.	RESOLVED	Cooperative re-weighed the maize and replaced the damp bags.	2026-11-15 04:54:59.300601+03	2026-11-15 04:53:00.525114+03	2026-11-15 04:54:59.300874+03	1	6	15
\.


--
-- Data for Name: django_admin_log; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.django_admin_log (id, action_time, object_id, object_repr, action_flag, change_message, content_type_id, user_id) FROM stdin;
\.


--
-- Data for Name: django_migrations; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.django_migrations (id, app, name, applied) FROM stdin;
1	contenttypes	0001_initial	2026-11-13 23:45:07.544232+03
2	contenttypes	0002_remove_content_type_name	2026-11-13 23:45:07.554395+03
3	auth	0001_initial	2026-11-13 23:45:07.61217+03
4	auth	0002_alter_permission_name_max_length	2026-11-13 23:45:07.621157+03
5	auth	0003_alter_user_email_max_length	2026-11-13 23:45:07.633942+03
6	auth	0004_alter_user_username_opts	2026-11-13 23:45:07.6412+03
7	auth	0005_alter_user_last_login_null	2026-11-13 23:45:07.649244+03
8	auth	0006_require_contenttypes_0002	2026-11-13 23:45:07.653269+03
9	auth	0007_alter_validators_add_error_messages	2026-11-13 23:45:07.661669+03
10	auth	0008_alter_user_username_max_length	2026-11-13 23:45:07.672425+03
11	auth	0009_alter_user_last_name_max_length	2026-11-13 23:45:07.679301+03
12	auth	0010_alter_group_name_max_length	2026-11-13 23:45:07.690961+03
13	auth	0011_update_proxy_permissions	2026-11-13 23:45:07.698932+03
14	auth	0012_alter_user_first_name_max_length	2026-11-13 23:45:07.705509+03
15	accounts	0001_initial	2026-11-13 23:45:07.784605+03
16	admin	0001_initial	2026-11-13 23:45:07.831595+03
17	admin	0002_logentry_remove_auto_add	2026-11-13 23:45:07.862383+03
18	admin	0003_logentry_add_action_flag_choices	2026-11-13 23:45:07.881262+03
19	sessions	0001_initial	2026-11-13 23:45:07.902231+03
20	commodities	0001_initial	2026-11-14 00:55:12.422844+03
21	farmers	0001_initial	2026-11-14 00:55:12.535287+03
22	cooperatives	0001_initial	2026-11-14 00:55:12.896848+03
23	marketplace	0001_initial	2026-11-14 00:55:13.105012+03
24	market_intel	0001_initial	2026-11-14 02:42:22.304937+03
25	orders	0001_initial	2026-11-14 14:49:00.250681+03
26	traceability	0001_initial	2026-11-14 15:57:32.944575+03
27	notifications	0001_initial	2026-11-14 23:36:15.393964+03
28	disputes	0001_initial	2026-11-15 00:56:58.839495+03
29	reviews	0001_initial	2026-11-15 00:56:59.029782+03
30	accounts	0002_loginattempt	2026-11-15 01:23:59.563326+03
\.


--
-- Data for Name: django_session; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.django_session (session_key, session_data, expire_date) FROM stdin;
f10ykh1z9yjt4sdbeguvpmiatg3wenbr	.eJxVjDsOwjAQBe_iGln-E1PScwZr17vGAeRIcVIh7o4spYD2zcx7iwT7VtPeeU0ziYvQ4vS7IeQntwHoAe2-yLy0bZ1RDkUetMvbQvy6Hu7fQYVeRw0MRBgJHU46ZiKVmaGcjfUxWI8Enq0BnY1DKjrYWKagweeIxSklPl8z5jlD:1xRzry:cqmFzBePL-m3TquupLSQwjKyS4cYzowlXLJyVU20h_I	2026-11-28 01:35:42.801521+03
yhzw5gdqx8ohomq6o18ko5ey7xk11q9m	.eJxVjEEOwiAQRe_C2hBkZOq4dO8ZCAODVA1NSrsy3l2adKHb997_b-XDuhS_Npn9mNRFDerwyzjEp9RNpEeo90nHqS7zyHpL9G6bvk1JXte9_TsooZW-PhliMoHPSJHZgQyA4LIghGyPbHKymHuTSIzN2SFQJIHO0AISq88X6nY35w:1xRzsD:8-y4ubgicid6XxJFBjA6xN-IwasQiYIuW0ElJ1FYbcM	2026-11-28 01:35:57.419733+03
8v3mwt76l8d64meaa8dx3jdtmoqrj5im	.eJxVjDsOwjAQBe_iGln-E1PScwZr17vGAeRIcVIh7o4spYD2zcx7iwT7VtPeeU0ziYvQ4vS7IeQntwHoAe2-yLy0bZ1RDkUetMvbQvy6Hu7fQYVeRw0MRBgJHU46ZiKVmaGcjfUxWI8Enq0BnY1DKjrYWKagweeIxSklPl8z5jlD:1xS1PJ:YctZMcfcqKET6a8Wb17sHv4_v6HVeb8GzSl1gKPZHEg	2026-11-28 03:14:13.936771+03
pnehj09s6i99mq2e8cqlwfg8tfqhcc4r	.eJxVjEEOwiAQRe_C2hBkZOq4dO8ZCAODVA1NSrsy3l2adKHb997_b-XDuhS_Npn9mNRFDerwyzjEp9RNpEeo90nHqS7zyHpL9G6bvk1JXte9_TsooZW-PhliMoHPSJHZgQyA4LIghGyPbHKymHuTSIzN2SFQJIHO0AISq88X6nY35w:1xS1Pg:eNqGeNcF1_L4PpA_-aND8ypVKXTBVaZfLbQ2XgC_0A8	2026-11-28 03:14:36.407553+03
k4gydoxe3m9sli0md7etq63h8db786ro	.eJxVjDkOwjAUBe_iGlkxXuJQ0ucM1t-MA8iR4qRC3B0ipYD2zcx7qQTbWtLWZEkTq4sK6vS7IdBD6g74DvU2a5rrukyod0UftOlxZnleD_fvoEAr3xqjINlsIRqEiKHrHZwBPEYQw2ihMwMxZQ8uhEwcpbfeDJEc-WycU-8PGqE46A:1xSCuL:7wWh9yVZZD-VUwk1gnHKeMfbwQ0N1gfEHsZZp9i8y7E	2026-11-28 15:31:01.93578+03
d4mhwle8ocea1dvw3xn7qa5ulifcmljd	.eJxVjDsOwjAQBe_iGln-E1PScwZr17vGAeRIcVIh7o4spYD2zcx7iwT7VtPeeU0ziYvQ4vS7IeQntwHoAe2-yLy0bZ1RDkUetMvbQvy6Hu7fQYVeRw0MRBgJHU46ZiKVmaGcjfUxWI8Enq0BnY1DKjrYWKagweeIxSklPl8z5jlD:1xSCv3:U7mk6rvnWg0pOjVGa8Iakeqx2chh3UU5yyV_Spqys6c	2026-11-28 15:31:45.542336+03
tz7aupqfj0697j85bdjty7waxccv50tp	.eJxVjDsOwjAQBe_iGlm2119Kes5grXdtEkCJFCcV4u4QKQW0b2beS2Tc1iFvvS55ZHEWWonT71iQHnXaCd9xus2S5mldxiJ3RR60y-vM9Xk53L-DAfvwrVNjbAZYB2CwpkTnOAVFzYPWzUfwBNESVFJKW-84GEsGU1TJomIr3h_3aDc_:1xSCxT:DCXTHjQ8L1nTgc_9u0NGtqIVocFrBGo2DPzuiTsfzW0	2026-11-28 15:34:15.382723+03
936k72ds6fs1eqwcuvm26k2vqilk814t	.eJxVjEEOwiAQRe_C2hBkZOq4dO8ZCAODVA1NSrsy3l2adKHb997_b-XDuhS_Npn9mNRFDerwyzjEp9RNpEeo90nHqS7zyHpL9G6bvk1JXte9_TsooZW-PhliMoHPSJHZgQyA4LIghGyPbHKymHuTSIzN2SFQJIHO0AISq88X6nY35w:1xSIKP:SYVQHulMVhWuGwVy3rPmOyHwtZ9t5BL2KgHp23zsy_k	2026-11-28 21:18:17.178642+03
mxpo9rqoccvogu97gnd3kgxs26jxtotr	.eJxVjDkOwjAUBe_iGlkxXuJQ0ucM1t-MA8iR4qRC3B0ipYD2zcx7qQTbWtLWZEkTq4sK6vS7IdBD6g74DvU2a5rrukyod0UftOlxZnleD_fvoEAr3xqjINlsIRqEiKHrHZwBPEYQw2ihMwMxZQ8uhEwcpbfeDJEc-WycU-8PGqE46A:1xSLRv:SD1w_GcerExrCrUxkb4OKoWjOwm_fOIfN9_R8H-8Psg	2026-11-29 00:38:15.665833+03
qw9au6stzvf1hlg8d5izfrfp883yjd1f	.eJxVjMEOwiAQRP-FsyFFCosevfcbyLLLStW0SWlPxn-XJj3oYS7z3sxbRdzWErealziyuirj1Om3TEjPPO2EHzjdZ03ztC5j0ruiD1r1MHN-3Q7376BgLW3dJeRkwYTeuD4AS-pZiAyAtZezQCAgAfGOKUgTxGbTefTEyC1efb4ZDDkJ:1xSLUI:VG9_wvjknbRqVFzwNZ0TJjVvIiAdRv2dQVpS-BBRa-g	2026-11-29 00:40:42.35629+03
m71a7i9qv6wu556vyx34darkre7b3jbj	.eJxVjEEOwiAQRe_C2hBkZOq4dO8ZCAODVA1NSrsy3l2adKHb997_b-XDuhS_Npn9mNRFDerwyzjEp9RNpEeo90nHqS7zyHpL9G6bvk1JXte9_TsooZW-PhliMoHPSJHZgQyA4LIghGyPbHKymHuTSIzN2SFQJIHO0AISq88X6nY35w:1xSLUj:xabjHiADUGHN-7tC4cPr22gMRgUVOkOyC3w5EHl786M	2026-11-29 00:41:09.306074+03
1wvjqxoxqwyzh1go0ghjm7p2s9tel75n	.eJxVjDkOwjAUBe_iGlkxXuJQ0ucM1t-MA8iR4qRC3B0ipYD2zcx7qQTbWtLWZEkTq4sK6vS7IdBD6g74DvU2a5rrukyod0UftOlxZnleD_fvoEAr3xqjINlsIRqEiKHrHZwBPEYQw2ihMwMxZQ8uhEwcpbfeDJEc-WycU-8PGqE46A:1xSPPU:zNFJRmQVkpNTLBIegCkkodgvIDQ7N63m8dtixOAfyFY	2026-11-29 04:52:00.872273+03
wdbyzfx4czzkjghqbyuhmb2qc6tk87wg	.eJxVjMEOwiAQRP-FsyFFCosevfcbyLLLStW0SWlPxn-XJj3oYS7z3sxbRdzWErealziyuirj1Om3TEjPPO2EHzjdZ03ztC5j0ruiD1r1MHN-3Q7376BgLW3dJeRkwYTeuD4AS-pZiAyAtZezQCAgAfGOKUgTxGbTefTEyC1efb4ZDDkJ:1xSPQU:LD_k_00IeEWJUTYAKL5w-wKlm77u-idy_dNlrHWpzFo	2026-11-29 04:53:02.545509+03
2h8e9k0v8623o8ots16hgw427e42sbmr	.eJxVjDsOwjAQBe_iGln-E1PScwZr17vGAeRIcVIh7o4spYD2zcx7iwT7VtPeeU0ziYvQ4vS7IeQntwHoAe2-yLy0bZ1RDkUetMvbQvy6Hu7fQYVeRw0MRBgJHU46ZiKVmaGcjfUxWI8Enq0BnY1DKjrYWKagweeIxSklPl8z5jlD:1xSPQX:8FtcDr3m6slEOmn4yuw4zrCajiOgSs4JrQr9mEP3hA8	2026-11-29 04:53:05.545896+03
nepzey8exw5o4zayk2r6faqo7hku0xqq	.eJxVjEEOwiAQRe_C2hBkZOq4dO8ZCAODVA1NSrsy3l2adKHb997_b-XDuhS_Npn9mNRFDerwyzjEp9RNpEeo90nHqS7zyHpL9G6bvk1JXte9_TsooZW-PhliMoHPSJHZgQyA4LIghGyPbHKymHuTSIzN2SFQJIHO0AISq88X6nY35w:1xSPSU:cHqOYn7cA3bDfOMbIUUtLRgYDjcqHCKtVWwlr8UIMBQ	2026-11-29 04:55:06.329918+03
drlw4vndx9lfi5i4a9rfotyf7hchwn0i	.eJxVjDsOwjAUBO_iGlny-htKes5gPdvPOIBiKZ8KcXeIlALanZl9iUjb2uK28BzHIs4iiNPvlig_eNpBudN06zL3aZ3HJHdFHnSR1174eTncv4NGS_vWhqA9Qh0cQFoHNXhXcvAgVKsICtawC1ys89rABwA1UarMSJmKeH8AtOM3dw:1xSPSV:3T-2_Mim8tDo7jgcWr16xChF-USqUyQ4HXm1OEkGZKQ	2026-11-29 04:55:07.998937+03
9whm33kfgge8rgzi6iyku2jt5h6awsqj	.eJxVjDkOwjAUBe_iGlkxXuJQ0ucM1t-MA8iR4qRC3B0ipYD2zcx7qQTbWtLWZEkTq4sK6vS7IdBD6g74DvU2a5rrukyod0UftOlxZnleD_fvoEAr3xqjINlsIRqEiKHrHZwBPEYQw2ihMwMxZQ8uhEwcpbfeDJEc-WycU-8PGqE46A:1xWD2S:-vUfrqli-CyDtiUK65aitwt5-4VOl_zWjH0lzkZR-1k	2026-12-09 16:27:56.2021+03
n97dd0p2ajqoz25ytihdvitsmhcdpkhw	.eJxVjEEOwiAQRe_C2hBkZOq4dO8ZCAODVA1NSrsy3l2adKHb997_b-XDuhS_Npn9mNRFDerwyzjEp9RNpEeo90nHqS7zyHpL9G6bvk1JXte9_TsooZW-PhliMoHPSJHZgQyA4LIghGyPbHKymHuTSIzN2SFQJIHO0AISq88X6nY35w:1xWt3L:qJJFqjS3QIhVwUls3mwokuToCHN8yR88vhpU871Tcig	2026-12-11 13:19:39.900544+03
\.


--
-- Data for Name: farmers_farmer_primary_commodities; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.farmers_farmer_primary_commodities (id, farmer_id, commodity_id) FROM stdin;
1	1	1
2	1	2
3	2	1
4	2	11
5	3	1
6	3	3
7	4	2
8	4	7
9	5	8
10	5	9
11	6	4
12	6	5
13	7	8
14	7	12
15	8	2
16	8	7
\.


--
-- Data for Name: market_intel_forecast; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.market_intel_forecast (id, district, forecast_for, predicted_price, predicted_quantity, method, r2_score, mae, n_records, created_at, commodity_id, trained_by_id) FROM stdin;
1	Luwero	2026-12-01	6097	195.62	LinearRegression	0.6471798099951966	111.84272781314023	14	2026-11-14 02:51:15.334283+03	2	\N
2	Mukono	2026-12-01	5921	201.68	LinearRegression	0.6687462598127045	121.14686962623902	14	2026-11-14 02:51:15.388172+03	2	\N
3	Kiira	2026-12-01	20561	86.26	LinearRegression	0.8827094566829783	214.1433817772018	14	2026-11-14 02:51:15.438277+03	4	\N
4	Kiira	2026-12-01	10605	255.49	LinearRegression	0.5195370469424443	171.84581554330558	14	2026-11-14 02:51:15.477458+03	5	\N
5	Luwero	2026-12-01	10146	49.70	LinearRegression	0.8339224013388651	119.1428440532718	14	2026-11-14 02:51:15.522368+03	7	\N
6	Kayunga	2026-12-01	1287	526.44	LinearRegression	0.6915206070058819	26.83045435162728	14	2026-11-14 02:51:15.585513+03	1	\N
7	Mukono	2026-12-01	1379	294.95	LinearRegression	0.82644579309055	17.72259897472306	14	2026-11-14 02:51:15.626374+03	1	\N
8	Masaka	2026-12-01	7791	77.80	LinearRegression	0.5476001219308648	185.9176639920008	14	2026-11-14 02:51:15.685807+03	8	\N
9	Kayunga	2026-12-01	3580	170.64	LinearRegression	0.4789730789339651	69.13330762935564	14	2026-11-14 02:51:15.741763+03	3	\N
10	Luwero	2026-12-01	3155	362.39	LinearRegression	0.4743594261204739	84.94362183741588	14	2026-11-14 02:51:15.807309+03	11	\N
\.


--
-- Data for Name: market_intel_pricerecord; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.market_intel_pricerecord (id, district, market, price_per_unit, quantity_offered, recorded_on, notes, created_at, commodity_id, recorded_by_id, unit_id) FROM stdin;
1	Mukono	Mukono demo market	1335	233.00	2026-09-05	Fictional demo observation for testing.	2026-11-14 02:51:13.546547+03	1	1	1
2	Mukono	Mukono demo market	1311	321.00	2026-08-20	Fictional demo observation for testing.	2026-11-14 02:51:13.567091+03	1	1	1
3	Mukono	Mukono demo market	1286	345.00	2026-07-05	Fictional demo observation for testing.	2026-11-14 02:51:13.57416+03	1	1	1
4	Mukono	Mukono demo market	1322	244.00	2026-06-11	Fictional demo observation for testing.	2026-11-14 02:51:13.581617+03	1	1	1
5	Mukono	Mukono demo market	1248	292.00	2026-05-11	Fictional demo observation for testing.	2026-11-14 02:51:13.588794+03	1	1	1
6	Mukono	Mukono demo market	1261	330.00	2026-04-14	Fictional demo observation for testing.	2026-11-14 02:51:13.595786+03	1	1	1
7	Mukono	Mukono demo market	1229	342.00	2026-03-06	Fictional demo observation for testing.	2026-11-14 02:51:13.604958+03	1	1	1
8	Mukono	Mukono demo market	1239	265.00	2026-02-21	Fictional demo observation for testing.	2026-11-14 02:51:13.614848+03	1	1	1
9	Mukono	Mukono demo market	1244	241.00	2026-01-10	Fictional demo observation for testing.	2026-11-14 02:51:13.624529+03	1	1	1
10	Mukono	Mukono demo market	1178	367.00	2025-12-18	Fictional demo observation for testing.	2026-11-14 02:51:13.631521+03	1	1	1
11	Mukono	Mukono demo market	1245	322.00	2025-11-18	Fictional demo observation for testing.	2026-11-14 02:51:13.639111+03	1	1	1
12	Mukono	Mukono demo market	1217	264.00	2025-10-15	Fictional demo observation for testing.	2026-11-14 02:51:13.64757+03	1	1	1
13	Mukono	Mukono demo market	1195	258.00	2025-09-11	Fictional demo observation for testing.	2026-11-14 02:51:13.656741+03	1	1	1
14	Mukono	Mukono demo market	1141	288.00	2025-08-19	Fictional demo observation for testing.	2026-11-14 02:51:13.663306+03	1	1	1
15	Kayunga	Kayunga demo market	1216	465.00	2026-09-10	Fictional demo observation for testing.	2026-11-14 02:51:13.677744+03	1	3	1
16	Kayunga	Kayunga demo market	1193	444.00	2026-08-20	Fictional demo observation for testing.	2026-11-14 02:51:13.685003+03	1	3	1
17	Kayunga	Kayunga demo market	1256	489.00	2026-07-07	Fictional demo observation for testing.	2026-11-14 02:51:13.692503+03	1	3	1
18	Kayunga	Kayunga demo market	1213	461.00	2026-06-12	Fictional demo observation for testing.	2026-11-14 02:51:13.699188+03	1	3	1
19	Kayunga	Kayunga demo market	1171	413.00	2026-05-06	Fictional demo observation for testing.	2026-11-14 02:51:13.70557+03	1	3	1
20	Kayunga	Kayunga demo market	1243	433.00	2026-04-13	Fictional demo observation for testing.	2026-11-14 02:51:13.712886+03	1	3	1
21	Kayunga	Kayunga demo market	1174	484.00	2026-03-20	Fictional demo observation for testing.	2026-11-14 02:51:13.71965+03	1	3	1
22	Kayunga	Kayunga demo market	1154	384.00	2026-02-08	Fictional demo observation for testing.	2026-11-14 02:51:13.726762+03	1	3	1
23	Kayunga	Kayunga demo market	1166	379.00	2026-01-07	Fictional demo observation for testing.	2026-11-14 02:51:13.733913+03	1	3	1
24	Kayunga	Kayunga demo market	1162	442.00	2025-12-09	Fictional demo observation for testing.	2026-11-14 02:51:13.740712+03	1	3	1
25	Kayunga	Kayunga demo market	1171	470.00	2025-11-16	Fictional demo observation for testing.	2026-11-14 02:51:13.747368+03	1	3	1
26	Kayunga	Kayunga demo market	1081	302.00	2025-10-10	Fictional demo observation for testing.	2026-11-14 02:51:13.753847+03	1	3	1
27	Kayunga	Kayunga demo market	1137	323.00	2025-09-19	Fictional demo observation for testing.	2026-11-14 02:51:13.760684+03	1	3	1
28	Kayunga	Kayunga demo market	1050	371.00	2025-08-19	Fictional demo observation for testing.	2026-11-14 02:51:13.767589+03	1	3	1
29	Mukono	Mukono demo market	5806	180.00	2026-09-08	Fictional demo observation for testing.	2026-11-14 02:51:13.781972+03	2	1	1
30	Mukono	Mukono demo market	5801	147.00	2026-08-13	Fictional demo observation for testing.	2026-11-14 02:51:13.788167+03	2	1	1
31	Mukono	Mukono demo market	5479	185.00	2026-07-12	Fictional demo observation for testing.	2026-11-14 02:51:13.794701+03	2	1	1
32	Mukono	Mukono demo market	5634	116.00	2026-06-11	Fictional demo observation for testing.	2026-11-14 02:51:13.801+03	2	1	1
33	Mukono	Mukono demo market	5730	172.00	2026-05-14	Fictional demo observation for testing.	2026-11-14 02:51:13.807605+03	2	1	1
34	Mukono	Mukono demo market	5778	127.00	2026-04-06	Fictional demo observation for testing.	2026-11-14 02:51:13.813985+03	2	1	1
35	Mukono	Mukono demo market	5746	172.00	2026-03-19	Fictional demo observation for testing.	2026-11-14 02:51:13.820153+03	2	1	1
36	Mukono	Mukono demo market	5725	164.00	2026-02-05	Fictional demo observation for testing.	2026-11-14 02:51:13.826841+03	2	1	1
37	Mukono	Mukono demo market	5334	163.00	2026-01-17	Fictional demo observation for testing.	2026-11-14 02:51:13.834104+03	2	1	1
38	Mukono	Mukono demo market	5302	180.00	2025-12-10	Fictional demo observation for testing.	2026-11-14 02:51:13.84111+03	2	1	1
39	Mukono	Mukono demo market	5191	176.00	2025-11-11	Fictional demo observation for testing.	2026-11-14 02:51:13.847696+03	2	1	1
40	Mukono	Mukono demo market	5512	112.00	2025-10-18	Fictional demo observation for testing.	2026-11-14 02:51:13.855186+03	2	1	1
41	Mukono	Mukono demo market	5357	186.00	2025-09-21	Fictional demo observation for testing.	2026-11-14 02:51:13.861617+03	2	1	1
42	Mukono	Mukono demo market	5110	122.00	2025-08-05	Fictional demo observation for testing.	2026-11-14 02:51:13.868285+03	2	1	1
43	Luwero	Luwero demo market	5914	184.00	2026-09-08	Fictional demo observation for testing.	2026-11-14 02:51:13.883112+03	2	5	1
44	Luwero	Luwero demo market	5759	201.00	2026-08-20	Fictional demo observation for testing.	2026-11-14 02:51:13.889748+03	2	5	1
45	Luwero	Luwero demo market	5415	203.00	2026-07-14	Fictional demo observation for testing.	2026-11-14 02:51:13.896425+03	2	5	1
46	Luwero	Luwero demo market	5469	219.00	2026-06-16	Fictional demo observation for testing.	2026-11-14 02:51:13.904774+03	2	5	1
47	Luwero	Luwero demo market	5773	193.00	2026-05-16	Fictional demo observation for testing.	2026-11-14 02:51:13.912969+03	2	5	1
48	Luwero	Luwero demo market	5327	204.00	2026-04-14	Fictional demo observation for testing.	2026-11-14 02:51:13.920187+03	2	5	1
49	Luwero	Luwero demo market	5370	154.00	2026-03-06	Fictional demo observation for testing.	2026-11-14 02:51:13.926996+03	2	5	1
50	Luwero	Luwero demo market	5576	182.00	2026-02-14	Fictional demo observation for testing.	2026-11-14 02:51:13.934363+03	2	5	1
51	Luwero	Luwero demo market	5420	241.00	2026-01-22	Fictional demo observation for testing.	2026-11-14 02:51:13.940895+03	2	5	1
52	Luwero	Luwero demo market	5296	193.00	2025-12-18	Fictional demo observation for testing.	2026-11-14 02:51:13.947175+03	2	5	1
53	Luwero	Luwero demo market	5478	171.00	2025-11-20	Fictional demo observation for testing.	2026-11-14 02:51:13.953775+03	2	5	1
54	Luwero	Luwero demo market	5427	241.00	2025-10-07	Fictional demo observation for testing.	2026-11-14 02:51:13.959911+03	2	5	1
55	Luwero	Luwero demo market	5349	190.00	2025-09-12	Fictional demo observation for testing.	2026-11-14 02:51:13.966184+03	2	5	1
56	Luwero	Luwero demo market	4966	192.00	2025-08-15	Fictional demo observation for testing.	2026-11-14 02:51:13.974077+03	2	5	1
57	Kiira	Kiira demo market	19729	123.00	2026-09-22	Fictional demo observation for testing.	2026-11-14 02:51:13.988449+03	4	2	1
58	Kiira	Kiira demo market	19128	99.00	2026-08-11	Fictional demo observation for testing.	2026-11-14 02:51:13.994668+03	4	2	1
59	Kiira	Kiira demo market	19513	94.00	2026-07-13	Fictional demo observation for testing.	2026-11-14 02:51:14.003193+03	4	2	1
60	Kiira	Kiira demo market	19051	114.00	2026-06-12	Fictional demo observation for testing.	2026-11-14 02:51:14.00975+03	4	2	1
61	Kiira	Kiira demo market	19415	134.00	2026-05-09	Fictional demo observation for testing.	2026-11-14 02:51:14.016349+03	4	2	1
62	Kiira	Kiira demo market	19282	91.00	2026-04-14	Fictional demo observation for testing.	2026-11-14 02:51:14.023055+03	4	2	1
63	Kiira	Kiira demo market	19548	132.00	2026-03-14	Fictional demo observation for testing.	2026-11-14 02:51:14.030271+03	4	2	1
64	Kiira	Kiira demo market	19254	114.00	2026-02-13	Fictional demo observation for testing.	2026-11-14 02:51:14.036205+03	4	2	1
65	Kiira	Kiira demo market	18739	107.00	2026-01-22	Fictional demo observation for testing.	2026-11-14 02:51:14.047323+03	4	2	1
66	Kiira	Kiira demo market	19052	110.00	2025-12-09	Fictional demo observation for testing.	2026-11-14 02:51:14.055778+03	4	2	1
67	Kiira	Kiira demo market	17750	107.00	2025-11-11	Fictional demo observation for testing.	2026-11-14 02:51:14.064251+03	4	2	1
68	Kiira	Kiira demo market	17985	132.00	2025-10-19	Fictional demo observation for testing.	2026-11-14 02:51:14.071246+03	4	2	1
69	Kiira	Kiira demo market	17982	121.00	2025-09-16	Fictional demo observation for testing.	2026-11-14 02:51:14.077698+03	4	2	1
70	Kiira	Kiira demo market	17298	149.00	2025-08-11	Fictional demo observation for testing.	2026-11-14 02:51:14.085045+03	4	2	1
71	Kiira	Kiira demo market	10655	261.00	2026-09-19	Fictional demo observation for testing.	2026-11-14 02:51:14.098387+03	5	2	1
72	Kiira	Kiira demo market	10464	252.00	2026-08-18	Fictional demo observation for testing.	2026-11-14 02:51:14.10532+03	5	2	1
73	Kiira	Kiira demo market	10153	285.00	2026-07-11	Fictional demo observation for testing.	2026-11-14 02:51:14.112225+03	5	2	1
74	Kiira	Kiira demo market	9918	303.00	2026-06-05	Fictional demo observation for testing.	2026-11-14 02:51:14.119034+03	5	2	1
75	Kiira	Kiira demo market	10369	295.00	2026-05-07	Fictional demo observation for testing.	2026-11-14 02:51:14.125856+03	5	2	1
76	Kiira	Kiira demo market	10400	295.00	2026-04-09	Fictional demo observation for testing.	2026-11-14 02:51:14.132717+03	5	2	1
77	Kiira	Kiira demo market	10191	276.00	2026-03-18	Fictional demo observation for testing.	2026-11-14 02:51:14.139031+03	5	2	1
78	Kiira	Kiira demo market	10132	237.00	2026-02-08	Fictional demo observation for testing.	2026-11-14 02:51:14.145396+03	5	2	1
79	Kiira	Kiira demo market	10222	235.00	2026-01-11	Fictional demo observation for testing.	2026-11-14 02:51:14.152193+03	5	2	1
80	Kiira	Kiira demo market	10040	251.00	2025-12-09	Fictional demo observation for testing.	2026-11-14 02:51:14.163053+03	5	2	1
81	Kiira	Kiira demo market	9401	255.00	2025-11-18	Fictional demo observation for testing.	2026-11-14 02:51:14.170968+03	5	2	1
82	Kiira	Kiira demo market	9700	189.00	2025-10-07	Fictional demo observation for testing.	2026-11-14 02:51:14.17807+03	5	2	1
83	Kiira	Kiira demo market	10005	231.00	2025-09-06	Fictional demo observation for testing.	2026-11-14 02:51:14.18439+03	5	2	1
84	Kiira	Kiira demo market	9885	247.00	2025-08-18	Fictional demo observation for testing.	2026-11-14 02:51:14.190802+03	5	2	1
85	Masaka	Masaka demo market	7408	71.00	2026-09-17	Fictional demo observation for testing.	2026-11-14 02:51:14.204502+03	8	4	3
86	Masaka	Masaka demo market	7856	60.00	2026-08-12	Fictional demo observation for testing.	2026-11-14 02:51:14.211097+03	8	4	3
87	Masaka	Masaka demo market	7657	75.00	2026-07-16	Fictional demo observation for testing.	2026-11-14 02:51:14.217455+03	8	4	3
88	Masaka	Masaka demo market	7400	62.00	2026-06-21	Fictional demo observation for testing.	2026-11-14 02:51:14.224448+03	8	4	3
89	Masaka	Masaka demo market	7140	61.00	2026-05-21	Fictional demo observation for testing.	2026-11-14 02:51:14.230974+03	8	4	3
90	Masaka	Masaka demo market	7121	56.00	2026-04-16	Fictional demo observation for testing.	2026-11-14 02:51:14.237329+03	8	4	3
91	Masaka	Masaka demo market	7505	52.00	2026-03-16	Fictional demo observation for testing.	2026-11-14 02:51:14.244119+03	8	4	3
92	Masaka	Masaka demo market	7351	62.00	2026-02-12	Fictional demo observation for testing.	2026-11-14 02:51:14.251094+03	8	4	3
93	Masaka	Masaka demo market	7414	71.00	2026-01-22	Fictional demo observation for testing.	2026-11-14 02:51:14.257452+03	8	4	3
94	Masaka	Masaka demo market	7002	55.00	2025-12-11	Fictional demo observation for testing.	2026-11-14 02:51:14.264707+03	8	4	3
95	Masaka	Masaka demo market	6854	47.00	2025-11-16	Fictional demo observation for testing.	2026-11-14 02:51:14.271511+03	8	4	3
96	Masaka	Masaka demo market	7152	72.00	2025-10-16	Fictional demo observation for testing.	2026-11-14 02:51:14.277756+03	8	4	3
97	Masaka	Masaka demo market	6772	52.00	2025-09-21	Fictional demo observation for testing.	2026-11-14 02:51:14.285618+03	8	4	3
98	Masaka	Masaka demo market	7082	47.00	2025-08-20	Fictional demo observation for testing.	2026-11-14 02:51:14.292313+03	8	4	3
99	Luwero	Luwero demo market	9981	67.00	2026-09-05	Fictional demo observation for testing.	2026-11-14 02:51:14.306088+03	7	5	1
100	Luwero	Luwero demo market	9917	60.00	2026-08-13	Fictional demo observation for testing.	2026-11-14 02:51:14.312392+03	7	5	1
101	Luwero	Luwero demo market	9723	65.00	2026-07-14	Fictional demo observation for testing.	2026-11-14 02:51:14.318612+03	7	5	1
102	Luwero	Luwero demo market	9793	99.00	2026-06-07	Fictional demo observation for testing.	2026-11-14 02:51:14.326288+03	7	5	1
103	Luwero	Luwero demo market	9829	95.00	2026-05-19	Fictional demo observation for testing.	2026-11-14 02:51:14.332946+03	7	5	1
104	Luwero	Luwero demo market	9836	91.00	2026-04-06	Fictional demo observation for testing.	2026-11-14 02:51:14.339201+03	7	5	1
105	Luwero	Luwero demo market	9833	74.00	2026-03-14	Fictional demo observation for testing.	2026-11-14 02:51:14.346608+03	7	5	1
106	Luwero	Luwero demo market	9626	64.00	2026-02-19	Fictional demo observation for testing.	2026-11-14 02:51:14.353262+03	7	5	1
107	Luwero	Luwero demo market	9172	88.00	2026-01-21	Fictional demo observation for testing.	2026-11-14 02:51:14.359951+03	7	5	1
108	Luwero	Luwero demo market	9372	83.00	2025-12-11	Fictional demo observation for testing.	2026-11-14 02:51:14.367219+03	7	5	1
109	Luwero	Luwero demo market	9201	67.00	2025-11-20	Fictional demo observation for testing.	2026-11-14 02:51:14.374216+03	7	5	1
110	Luwero	Luwero demo market	9209	72.00	2025-10-22	Fictional demo observation for testing.	2026-11-14 02:51:14.380727+03	7	5	1
111	Luwero	Luwero demo market	8719	70.00	2025-09-14	Fictional demo observation for testing.	2026-11-14 02:51:14.387503+03	7	5	1
112	Luwero	Luwero demo market	9225	97.00	2025-08-10	Fictional demo observation for testing.	2026-11-14 02:51:14.394571+03	7	5	1
113	Luwero	Luwero demo market	3143	457.00	2026-09-16	Fictional demo observation for testing.	2026-11-14 02:51:14.407847+03	11	5	1
114	Luwero	Luwero demo market	2927	344.00	2026-08-06	Fictional demo observation for testing.	2026-11-14 02:51:14.41449+03	11	5	1
115	Luwero	Luwero demo market	3115	457.00	2026-07-20	Fictional demo observation for testing.	2026-11-14 02:51:14.422429+03	11	5	1
116	Luwero	Luwero demo market	3059	401.00	2026-06-19	Fictional demo observation for testing.	2026-11-14 02:51:14.43079+03	11	5	1
117	Luwero	Luwero demo market	3120	360.00	2026-05-06	Fictional demo observation for testing.	2026-11-14 02:51:14.437515+03	11	5	1
118	Luwero	Luwero demo market	3054	451.00	2026-04-20	Fictional demo observation for testing.	2026-11-14 02:51:14.445266+03	11	5	1
119	Luwero	Luwero demo market	2960	326.00	2026-03-10	Fictional demo observation for testing.	2026-11-14 02:51:14.454209+03	11	5	1
120	Luwero	Luwero demo market	2782	379.00	2026-02-21	Fictional demo observation for testing.	2026-11-14 02:51:14.461255+03	11	5	1
121	Luwero	Luwero demo market	2770	304.00	2026-01-22	Fictional demo observation for testing.	2026-11-14 02:51:14.467833+03	11	5	1
122	Luwero	Luwero demo market	2983	359.00	2025-12-07	Fictional demo observation for testing.	2026-11-14 02:51:14.47414+03	11	5	1
123	Luwero	Luwero demo market	2986	337.00	2025-11-19	Fictional demo observation for testing.	2026-11-14 02:51:14.481074+03	11	5	1
124	Luwero	Luwero demo market	2875	359.00	2025-10-06	Fictional demo observation for testing.	2026-11-14 02:51:14.488425+03	11	5	1
125	Luwero	Luwero demo market	2905	357.00	2025-09-19	Fictional demo observation for testing.	2026-11-14 02:51:14.494972+03	11	5	1
126	Luwero	Luwero demo market	2673	433.00	2025-08-20	Fictional demo observation for testing.	2026-11-14 02:51:14.50192+03	11	5	1
127	Kayunga	Kayunga demo market	3438	183.00	2026-09-07	Fictional demo observation for testing.	2026-11-14 02:51:14.51909+03	3	3	1
128	Kayunga	Kayunga demo market	3358	154.00	2026-08-06	Fictional demo observation for testing.	2026-11-14 02:51:14.528811+03	3	3	1
129	Kayunga	Kayunga demo market	3580	140.00	2026-07-12	Fictional demo observation for testing.	2026-11-14 02:51:14.53779+03	3	3	1
130	Kayunga	Kayunga demo market	3397	153.00	2026-06-08	Fictional demo observation for testing.	2026-11-14 02:51:14.54499+03	3	3	1
131	Kayunga	Kayunga demo market	3346	215.00	2026-05-15	Fictional demo observation for testing.	2026-11-14 02:51:14.551603+03	3	3	1
132	Kayunga	Kayunga demo market	3538	157.00	2026-04-05	Fictional demo observation for testing.	2026-11-14 02:51:14.558754+03	3	3	1
133	Kayunga	Kayunga demo market	3373	160.00	2026-03-14	Fictional demo observation for testing.	2026-11-14 02:51:14.565505+03	3	3	1
134	Kayunga	Kayunga demo market	3285	144.00	2026-02-17	Fictional demo observation for testing.	2026-11-14 02:51:14.571703+03	3	3	1
135	Kayunga	Kayunga demo market	3480	187.00	2026-01-14	Fictional demo observation for testing.	2026-11-14 02:51:14.57833+03	3	3	1
136	Kayunga	Kayunga demo market	3330	219.00	2025-12-15	Fictional demo observation for testing.	2026-11-14 02:51:14.585312+03	3	3	1
137	Kayunga	Kayunga demo market	3371	141.00	2025-11-14	Fictional demo observation for testing.	2026-11-14 02:51:14.592481+03	3	3	1
138	Kayunga	Kayunga demo market	3301	177.00	2025-10-10	Fictional demo observation for testing.	2026-11-14 02:51:14.59937+03	3	3	1
139	Kayunga	Kayunga demo market	3139	159.00	2025-09-17	Fictional demo observation for testing.	2026-11-14 02:51:14.607523+03	3	3	1
140	Kayunga	Kayunga demo market	3221	182.00	2025-08-11	Fictional demo observation for testing.	2026-11-14 02:51:14.614698+03	3	3	1
141	Masaka	Masaka demo market	4958	104.00	2026-09-09	Fictional demo observation for testing.	2026-11-14 02:51:14.627325+03	12	4	1
142	Masaka	Masaka demo market	4663	69.00	2026-08-12	Fictional demo observation for testing.	2026-11-14 02:51:14.632549+03	12	4	1
143	Masaka	Masaka demo market	4845	86.00	2026-07-06	Fictional demo observation for testing.	2026-11-14 02:51:14.637795+03	12	4	1
144	Masaka	Masaka demo market	905	254.00	2026-09-11	Fictional demo observation for testing.	2026-11-14 02:51:14.649296+03	9	4	1
145	Masaka	Masaka demo market	948	278.00	2026-08-08	Fictional demo observation for testing.	2026-11-14 02:51:14.654816+03	9	4	1
146	Masaka	Masaka demo market	878	297.00	2026-07-06	Fictional demo observation for testing.	2026-11-14 02:51:14.659952+03	9	4	1
147	Masaka	Masaka demo market	898	191.00	2026-06-16	Fictional demo observation for testing.	2026-11-14 02:51:14.665302+03	9	4	1
148	Masaka	Masaka demo market	887	242.00	2026-05-13	Fictional demo observation for testing.	2026-11-14 02:51:14.670965+03	9	4	1
\.


--
-- Data for Name: notifications_notification; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.notifications_notification (id, verb, link, is_read, created_at, actor_id, recipient_id) FROM stdin;
1	New order DEMO-ORD-001 placed for Maize — awaiting the seller's decision.	/orders/1/	f	2026-11-14 23:36:55.692838+03	\N	7
3	Payment of 120,000 UGX recorded for order DEMO-ORD-001 — awaiting confirmation.	/orders/1/	f	2026-11-14 23:36:55.762929+03	\N	1
4	Order DEMO-ORD-003 completed — thank you for trading fairly.	/orders/3/	t	2026-11-14 23:36:55.775549+03	\N	6
6	Dispute raised on order DEMO-ORD-001: Quality of produce	/orders/1/	f	2026-11-15 04:53:00.544532+03	6	1
7	Dispute raised on order DEMO-ORD-001: Quality of produce	/orders/1/	f	2026-11-15 04:53:00.55484+03	6	7
8	Dispute on order DEMO-ORD-001 resolved: Cooperative re-weighed the maize and replaced the damp bags.	/orders/1/	f	2026-11-15 04:54:59.367991+03	15	1
10	Dispute on order DEMO-ORD-001 resolved: Cooperative re-weighed the maize and replaced the damp bags.	/orders/1/	f	2026-11-15 04:54:59.384987+03	15	7
12	New order FT-261117-FC2F5F placed for Sunflower	/orders/7/	f	2026-11-17 13:57:23.328669+03	16	1
13	Order FT-261117-FC2F5F accepted — stock reserved and delivery tracking opened.	/orders/7/	f	2026-11-17 14:01:10.990866+03	8	16
11	New order FT-261117-FC2F5F placed for Sunflower	/orders/7/	t	2026-11-17 13:57:23.322508+03	16	8
5	New 5-star review on order FT-261114-9FCAE5: “Excellent maize, clean weight and on time.”	/orders/6/	t	2026-11-15 04:52:01.452883+03	6	8
14	Order FT-261117-FC2F5F dispatched — delivery is on its way.	/orders/7/	t	2026-11-17 14:01:41.509588+03	8	16
15	Payment of 980,000 UGX recorded for order FT-261117-FC2F5F — awaiting confirmation.	/orders/7/	f	2026-11-17 14:06:50.045044+03	16	8
16	Payment of 980,000 UGX recorded for order FT-261117-FC2F5F — awaiting confirmation.	/orders/7/	f	2026-11-17 14:06:50.52651+03	16	1
17	Buyer confirmed receipt of order FT-261117-FC2F5F.	/orders/7/	f	2026-11-17 14:07:02.824014+03	16	8
18	Buyer confirmed receipt of order FT-261117-FC2F5F.	/orders/7/	f	2026-11-17 14:07:02.828599+03	16	1
9	Dispute on order DEMO-ORD-001 resolved: Cooperative re-weighed the maize and replaced the damp bags.	/orders/1/	t	2026-11-15 04:54:59.379041+03	15	6
2	Order DEMO-ORD-001 accepted — stock reserved and delivery tracking opened.	/orders/1/	t	2026-11-14 23:36:55.749436+03	\N	6
\.


--
-- Data for Name: orders_delivery; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.orders_delivery (id, status, notes, dispatched_at, received_at, created_at, updated_at, dispatched_by_id, received_by_id, order_id) FROM stdin;
1	DISPATCHED	Collected by cooperative transport, bagged and tagged.	2026-11-14 14:56:45.457224+03	\N	2026-11-14 14:56:45.411668+03	2026-11-14 14:56:45.457493+03	1	\N	1
2	RECEIVED	Collected by cooperative transport, bagged and tagged.	2026-11-14 14:56:45.54805+03	2026-11-14 14:56:45.552666+03	2026-11-14 14:56:45.533514+03	2026-11-14 14:56:45.553041+03	4	6	3
3	RECEIVED	Loaded on cooperative truck.	2026-11-14 15:32:21.0248+03	2026-11-14 15:32:22.263804+03	2026-11-14 15:31:46.12225+03	2026-11-14 15:32:22.264033+03	1	6	6
4	RECEIVED		2026-11-17 14:01:41.502345+03	2026-11-17 14:07:02.703092+03	2026-11-17 14:01:10.97891+03	2026-11-17 14:07:02.704252+03	8	16	7
\.


--
-- Data for Name: orders_payment; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.orders_payment (id, amount, method, reference, status, recorded_at, decided_at, decision_notes, decided_by_id, order_id, recorded_by_id) FROM stdin;
1	120000	MOBILE_MONEY	DEMO-MMO-001	CONFIRMED	2026-11-14 14:56:45.419983+03	2026-11-14 14:56:45.450332+03	Mobile money receipt checked.	1	1	6
2	140000	MOBILE_MONEY	DEMO-MMO-003	CONFIRMED	2026-11-14 14:56:45.542594+03	2026-11-14 14:56:45.544849+03	Mobile money receipt checked.	4	3	6
3	140000	MOBILE_MONEY	MMO-SMOKE-1	CONFIRMED	2026-11-14 15:33:05.808905+03	2026-11-14 15:33:46.180622+03	Checked.	1	6	6
4	980000	MOBILE_MONEY	23232223	PENDING	2026-11-17 14:06:49.521433+03	\N		\N	7	16
\.


--
-- Data for Name: reviews_review; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.reviews_review (id, rating, comment, created_at, author_id, order_id, recipient_id) FROM stdin;
1	5	Grade A matooke arrived fresh and on time. The chain-of-custody log matched the delivery — a smooth, transparent trade.	2026-11-15 01:08:45.223211+03	6	3	11
2	5	Buyer confirmed receipt the same day and the full agreed amount cleared without deductions. A pleasure to work with.	2026-11-15 01:08:45.238928+03	11	3	6
3	5	Excellent maize, clean weight and on time.	2026-11-15 04:52:01.441676+03	6	6	8
\.


--
-- Data for Name: traceability_tracebatch; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.traceability_tracebatch (id, batch_code, trace_token, quantity, harvest_date, quality_grade, notes, created_at, updated_at, commodity_id, cooperative_id, created_by_id, farmer_id, listing_id, order_id, unit_id) FROM stdin;
1	FTB-261114-6FCC19	demo-trace-001	100.00	2026-11-11	A	Sun-dried, hand-sorted and bagged on the farm.	2026-11-14 16:07:17.643419+03	2026-11-14 16:07:17.643471+03	1	1	7	1	1	1	1
2	FTB-261114-F56AE1	demo-trace-002	20.00	2026-11-13	A	Sun-dried, hand-sorted and bagged on the farm.	2026-11-14 16:07:17.774949+03	2026-11-14 16:07:17.774974+03	8	4	11	5	9	3	3
3	FTB-261114-8622D8	demo-trace-003	100.00	2026-11-11	A	Sun-dried, hand-sorted and bagged on the farm.	2026-11-14 16:07:17.87582+03	2026-11-14 16:07:17.875847+03	2	5	14	8	11	\N	1
\.


--
-- Data for Name: traceability_traceevent; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.traceability_traceevent (id, event_type, occurred_at, description, location, created_at, batch_id, recorded_by_id) FROM stdin;
1	HARVESTED	2026-11-11 12:00:00+03	Harvested in the field.	Nagojje, Mukono	2026-11-14 16:07:17.667425+03	1	7
2	INSPECTED	2026-11-12 12:00:00+03	Graded and inspected by the cooperative officer.	Kajjansi, Mukono	2026-11-14 16:07:17.690256+03	1	1
3	PACKED	2026-11-13 12:00:00+03	Bagged, tagged and stored before dispatch.	Kajjansi, Mukono	2026-11-14 16:07:17.694254+03	1	1
4	LISTED	2026-11-14 12:00:00+03	Offered on the FairTradeUG marketplace.	Kajjansi, Mukono	2026-11-14 16:07:17.700852+03	1	1
5	DISPATCHED	2026-11-14 14:56:45.457224+03	Handed to transport for delivery to the buyer.	Kajjansi, Mukono	2026-11-14 16:07:17.709031+03	1	1
6	HARVESTED	2026-11-13 12:00:00+03	Harvested in the field.	Kako, Masaka	2026-11-14 16:07:17.787342+03	2	11
7	INSPECTED	2026-11-14 12:00:00+03	Graded and inspected by the cooperative officer.	Kako, Masaka	2026-11-14 16:07:17.803215+03	2	4
8	PACKED	2026-11-14 16:07:17.806909+03	Bagged, tagged and stored before dispatch.	Kako, Masaka	2026-11-14 16:07:17.807455+03	2	4
9	LISTED	2026-11-14 16:07:17.810296+03	Offered on the FairTradeUG marketplace.	Kako, Masaka	2026-11-14 16:07:17.810827+03	2	4
10	DISPATCHED	2026-11-14 14:56:45.54805+03	Handed to transport for delivery to the buyer.	Kako, Masaka	2026-11-14 16:07:17.822655+03	2	4
11	RECEIVED	2026-11-14 14:56:45.552666+03	Received and checked by the buyer.	Kako, Masaka	2026-11-14 16:07:17.82588+03	2	4
12	HARVESTED	2026-11-11 12:00:00+03	Harvested in the field.	Kikandwa, Luwero	2026-11-14 16:07:17.884224+03	3	14
13	INSPECTED	2026-11-12 12:00:00+03	Graded and inspected by the cooperative officer.	Luweero Town Council, Luwero	2026-11-14 16:07:17.897862+03	3	5
14	PACKED	2026-11-13 12:00:00+03	Bagged, tagged and stored before dispatch.	Luweero Town Council, Luwero	2026-11-14 16:07:17.902705+03	3	5
15	LISTED	2026-11-14 12:00:00+03	Offered on the FairTradeUG marketplace.	Luweero Town Council, Luwero	2026-11-14 16:07:17.906356+03	3	5
\.


--
-- Name: accounts_loginattempt_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.accounts_loginattempt_id_seq', 17, true);


--
-- Name: accounts_user_groups_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.accounts_user_groups_id_seq', 1, false);


--
-- Name: accounts_user_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.accounts_user_id_seq', 16, true);


--
-- Name: accounts_user_user_permissions_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.accounts_user_user_permissions_id_seq', 1, false);


--
-- Name: auth_group_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.auth_group_id_seq', 1, false);


--
-- Name: auth_group_permissions_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.auth_group_permissions_id_seq', 1, false);


--
-- Name: auth_permission_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.auth_permission_id_seq', 96, true);


--
-- Name: commodities_commodity_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.commodities_commodity_id_seq', 12, true);


--
-- Name: commodities_unit_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.commodities_unit_id_seq', 5, true);


--
-- Name: cooperatives_cooperative_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.cooperatives_cooperative_id_seq', 5, true);


--
-- Name: cooperatives_cooperativemembership_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.cooperatives_cooperativemembership_id_seq', 8, true);


--
-- Name: cooperatives_cooperativeofficer_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.cooperatives_cooperativeofficer_id_seq', 5, true);


--
-- Name: disputes_dispute_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.disputes_dispute_id_seq', 2, true);


--
-- Name: django_admin_log_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.django_admin_log_id_seq', 1, false);


--
-- Name: django_content_type_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.django_content_type_id_seq', 24, true);


--
-- Name: django_migrations_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.django_migrations_id_seq', 30, true);


--
-- Name: farmers_farmer_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.farmers_farmer_id_seq', 8, true);


--
-- Name: farmers_farmer_primary_commodities_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.farmers_farmer_primary_commodities_id_seq', 16, true);


--
-- Name: market_intel_forecast_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.market_intel_forecast_id_seq', 10, true);


--
-- Name: market_intel_pricerecord_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.market_intel_pricerecord_id_seq', 148, true);


--
-- Name: marketplace_producelisting_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.marketplace_producelisting_id_seq', 34, true);


--
-- Name: notifications_notification_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.notifications_notification_id_seq', 18, true);


--
-- Name: orders_delivery_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.orders_delivery_id_seq', 4, true);


--
-- Name: orders_order_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.orders_order_id_seq', 7, true);


--
-- Name: orders_payment_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.orders_payment_id_seq', 4, true);


--
-- Name: reviews_review_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.reviews_review_id_seq', 3, true);


--
-- Name: traceability_tracebatch_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.traceability_tracebatch_id_seq', 3, true);


--
-- Name: traceability_traceevent_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.traceability_traceevent_id_seq', 15, true);


--
-- PostgreSQL database dump complete
--


