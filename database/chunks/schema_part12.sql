

--
-- Name: auth_permission auth_permission_content_type_id_2f476e4b_fk_django_co; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.auth_permission
    ADD CONSTRAINT auth_permission_content_type_id_2f476e4b_fk_django_co FOREIGN KEY (content_type_id) REFERENCES public.django_content_type(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: commodities_commodity commodities_commodit_default_unit_id_6a124523_fk_commoditi; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.commodities_commodity
    ADD CONSTRAINT commodities_commodit_default_unit_id_6a124523_fk_commoditi FOREIGN KEY (default_unit_id) REFERENCES public.commodities_unit(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: cooperatives_cooperativemembership cooperatives_coopera_cooperative_id_163e7d1c_fk_cooperati; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cooperatives_cooperativemembership
    ADD CONSTRAINT cooperatives_coopera_cooperative_id_163e7d1c_fk_cooperati FOREIGN KEY (cooperative_id) REFERENCES public.cooperatives_cooperative(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: cooperatives_cooperativeofficer cooperatives_coopera_cooperative_id_ad0d8ae3_fk_cooperati; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cooperatives_cooperativeofficer
    ADD CONSTRAINT cooperatives_coopera_cooperative_id_ad0d8ae3_fk_cooperati FOREIGN KEY (cooperative_id) REFERENCES public.cooperatives_cooperative(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: cooperatives_cooperativemembership cooperatives_coopera_decided_by_id_5ac8f68a_fk_accounts_; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cooperatives_cooperativemembership
    ADD CONSTRAINT cooperatives_coopera_decided_by_id_5ac8f68a_fk_accounts_ FOREIGN KEY (decided_by_id) REFERENCES public.accounts_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: cooperatives_cooperativemembership cooperatives_coopera_farmer_id_5db9451b_fk_farmers_f; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cooperatives_cooperativemembership
    ADD CONSTRAINT cooperatives_coopera_farmer_id_5db9451b_fk_farmers_f FOREIGN KEY (farmer_id) REFERENCES public.farmers_farmer(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: cooperatives_cooperativeofficer cooperatives_coopera_user_id_208e6ebe_fk_accounts_; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cooperatives_cooperativeofficer
    ADD CONSTRAINT cooperatives_coopera_user_id_208e6ebe_fk_accounts_ FOREIGN KEY (user_id) REFERENCES public.accounts_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: disputes_dispute disputes_dispute_order_id_0f24a9e3_fk_orders_order_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.disputes_dispute
    ADD CONSTRAINT disputes_dispute_order_id_0f24a9e3_fk_orders_order_id FOREIGN KEY (order_id) REFERENCES public.orders_order(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: disputes_dispute disputes_dispute_raised_by_id_cc59eeb4_fk_accounts_user_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.disputes_dispute
    ADD CONSTRAINT disputes_dispute_raised_by_id_cc59eeb4_fk_accounts_user_id FOREIGN KEY (raised_by_id) REFERENCES public.accounts_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: disputes_dispute disputes_dispute_resolved_by_id_100fd82f_fk_accounts_user_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.disputes_dispute
    ADD CONSTRAINT disputes_dispute_resolved_by_id_100fd82f_fk_accounts_user_id FOREIGN KEY (resolved_by_id) REFERENCES public.accounts_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: django_admin_log django_admin_log_content_type_id_c4bce8eb_fk_django_co; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.django_admin_log
    ADD CONSTRAINT django_admin_log_content_type_id_c4bce8eb_fk_django_co FOREIGN KEY (content_type_id) REFERENCES public.django_content_type(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: django_admin_log django_admin_log_user_id_c564eba6_fk_accounts_user_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.django_admin_log
    ADD CONSTRAINT django_admin_log_user_id_c564eba6_fk_accounts_user_id FOREIGN KEY (user_id) REFERENCES public.accounts_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: farmers_farmer_primary_commodities farmers_farmer_prima_commodity_id_614eceed_fk_commoditi; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.farmers_farmer_primary_commodities
    ADD CONSTRAINT farmers_farmer_prima_commodity_id_614eceed_fk_commoditi FOREIGN KEY (commodity_id) REFERENCES public.commodities_commodity(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: farmers_farmer_primary_commodities farmers_farmer_prima_farmer_id_5a9c9718_fk_farmers_f; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.farmers_farmer_primary_commodities
    ADD CONSTRAINT farmers_farmer_prima_farmer_id_5a9c9718_fk_farmers_f FOREIGN KEY (farmer_id) REFERENCES public.farmers_farmer(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: farmers_farmer farmers_farmer_user_id_b53123ab_fk_accounts_user_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.farmers_farmer
    ADD CONSTRAINT farmers_farmer_user_id_b53123ab_fk_accounts_user_id FOREIGN KEY (user_id) REFERENCES public.accounts_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: market_intel_forecast market_intel_forecas_commodity_id_c75c6ab1_fk_commoditi; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.market_intel_forecast
    ADD CONSTRAINT market_intel_forecas_commodity_id_c75c6ab1_fk_commoditi FOREIGN KEY (commodity_id) REFERENCES public.commodities_commodity(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: market_intel_forecast market_intel_forecas_trained_by_id_a0da8908_fk_accounts_; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.market_intel_forecast
    ADD CONSTRAINT market_intel_forecas_trained_by_id_a0da8908_fk_accounts_ FOREIGN KEY (trained_by_id) REFERENCES public.accounts_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: market_intel_pricerecord market_intel_pricere_commodity_id_b5f8ba6f_fk_commoditi; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.market_intel_pricerecord
    ADD CONSTRAINT market_intel_pricere_commodity_id_b5f8ba6f_fk_commoditi FOREIGN KEY (commodity_id) REFERENCES public.commodities_commodity(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: market_intel_pricerecord market_intel_pricere_recorded_by_id_faba3006_fk_accounts_; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.market_intel_pricerecord
    ADD CONSTRAINT market_intel_pricere_recorded_by_id_faba3006_fk_accounts_ FOREIGN KEY (recorded_by_id) REFERENCES public.accounts_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: market_intel_pricerecord market_intel_pricere_unit_id_65899f66_fk_commoditi; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.market_intel_pricerecord
    ADD CONSTRAINT market_intel_pricere_unit_id_65899f66_fk_commoditi FOREIGN KEY (unit_id) REFERENCES public.commodities_unit(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: marketplace_producelisting marketplace_producel_commodity_id_214870f4_fk_commoditi; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.marketplace_producelisting
    ADD CONSTRAINT marketplace_producel_commodity_id_214870f4_fk_commoditi FOREIGN KEY (commodity_id) REFERENCES public.commodities_commodity(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: marketplace_producelisting marketplace_producel_cooperative_id_0ed4c43a_fk_cooperati; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.marketplace_producelisting
    ADD CONSTRAINT marketplace_producel_cooperative_id_0ed4c43a_fk_cooperati FOREIGN KEY (cooperative_id) REFERENCES public.cooperatives_cooperative(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: marketplace_producelisting marketplace_producel_farmer_id_1ad0febc_fk_farmers_f; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.marketplace_producelisting
    ADD CONSTRAINT marketplace_producel_farmer_id_1ad0febc_fk_farmers_f FOREIGN KEY (farmer_id) REFERENCES public.farmers_farmer(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: marketplace_producelisting marketplace_producel_reviewed_by_id_86a4841c_fk_accounts_; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.marketplace_producelisting
    ADD CONSTRAINT marketplace_producel_reviewed_by_id_86a4841c_fk_accounts_ FOREIGN KEY (reviewed_by_id) REFERENCES public.accounts_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: marketplace_producelisting marketplace_producel_unit_id_5f45fee4_fk_commoditi; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.marketplace_producelisting
    ADD CONSTRAINT marketplace_producel_unit_id_5f45fee4_fk_commoditi FOREIGN KEY (unit_id) REFERENCES public.commodities_unit(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: notifications_notification notifications_notifi_actor_id_ec6170c3_fk_accounts_; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.notifications_notification
    ADD CONSTRAINT notifications_notifi_actor_id_ec6170c3_fk_accounts_ FOREIGN KEY (actor_id) REFERENCES public.accounts_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: notifications_notification notifications_notifi_recipient_id_d055f3f0_fk_accounts_; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.notifications_notification
    ADD CONSTRAINT notifications_notifi_recipient_id_d055f3f0_fk_accounts_ FOREIGN KEY (recipient_id) REFERENCES public.accounts_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: orders_delivery orders_delivery_dispatched_by_id_6cdc529f_fk_accounts_user_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.orders_delivery
    ADD CONSTRAINT orders_delivery_dispatched_by_id_6cdc529f_fk_accounts_user_id FOREIGN KEY (dispatched_by_id) REFERENCES public.accounts_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: orders_delivery orders_delivery_order_id_08b5bcf9_fk_orders_order_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.orders_delivery
    ADD CONSTRAINT orders_delivery_order_id_08b5bcf9_fk_orders_order_id FOREIGN KEY (order_id) REFERENCES public.orders_order(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: orders_delivery orders_delivery_received_by_id_ff4ba3f7_fk_accounts_user_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.orders_delivery
    ADD CONSTRAINT orders_delivery_received_by_id_ff4ba3f7_fk_accounts_user_id FOREIGN KEY (received_by_id) REFERENCES public.accounts_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: orders_order orders_order_buyer_id_26195532_fk_accounts_user_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.orders_order
    ADD CONSTRAINT orders_order_buyer_id_26195532_fk_accounts_user_id FOREIGN KEY (buyer_id) REFERENCES public.accounts_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: orders_order orders_order_completed_by_id_89bbe85b_fk_accounts_user_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.orders_order
    ADD CONSTRAINT orders_order_completed_by_id_89bbe85b_fk_accounts_user_id FOREIGN KEY (completed_by_id) REFERENCES public.accounts_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: orders_order orders_order_decided_by_id_eb698f3c_fk_accounts_user_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.orders_order
    ADD CONSTRAINT orders_order_decided_by_id_eb698f3c_fk_accounts_user_id FOREIGN KEY (decided_by_id) REFERENCES public.accounts_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: orders_order orders_order_listing_id_6f1ba63a_fk_marketpla; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.orders_order
    ADD CONSTRAINT orders_order_listing_id_6f1ba63a_fk_marketpla FOREIGN KEY (listing_id) REFERENCES public.marketplace_producelisting(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: orders_payment orders_payment_decided_by_id_203abed5_fk_accounts_user_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.orders_payment
    ADD CONSTRAINT orders_payment_decided_by_id_203abed5_fk_accounts_user_id FOREIGN KEY (decided_by_id) REFERENCES public.accounts_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: orders_payment orders_payment_order_id_bdccf250_fk_orders_order_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.orders_payment
    ADD CONSTRAINT orders_payment_order_id_bdccf250_fk_orders_order_id FOREIGN KEY (order_id) REFERENCES public.orders_order(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: orders_payment orders_payment_recorded_by_id_73c3c223_fk_accounts_user_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.orders_payment
    ADD CONSTRAINT orders_payment_recorded_by_id_73c3c223_fk_accounts_user_id FOREIGN KEY (recorded_by_id) REFERENCES public.accounts_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: reviews_review reviews_review_author_id_ed71e278_fk_accounts_user_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reviews_review
    ADD CONSTRAINT reviews_review_author_id_ed71e278_fk_accounts_user_id FOREIGN KEY (author_id) REFERENCES public.accounts_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: reviews_review reviews_review_order_id_5b59ebd8_fk_orders_order_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reviews_review
    ADD CONSTRAINT reviews_review_order_id_5b59ebd8_fk_orders_order_id FOREIGN KEY (order_id) REFERENCES public.orders_order(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: reviews_review reviews_review_recipient_id_7d8b9220_fk_accounts_user_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reviews_review
    ADD CONSTRAINT reviews_review_recipient_id_7d8b9220_fk_accounts_user_id FOREIGN KEY (recipient_id) REFERENCES public.accounts_user(id) DEFERRABLE INITIALLY DEFERRED;
