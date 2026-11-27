

--
-- Name: traceability_tracebatch traceability_traceba_commodity_id_d1df4b4a_fk_commoditi; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.traceability_tracebatch
    ADD CONSTRAINT traceability_traceba_commodity_id_d1df4b4a_fk_commoditi FOREIGN KEY (commodity_id) REFERENCES public.commodities_commodity(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: traceability_tracebatch traceability_traceba_cooperative_id_5866416a_fk_cooperati; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.traceability_tracebatch
    ADD CONSTRAINT traceability_traceba_cooperative_id_5866416a_fk_cooperati FOREIGN KEY (cooperative_id) REFERENCES public.cooperatives_cooperative(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: traceability_tracebatch traceability_traceba_created_by_id_89cf82b4_fk_accounts_; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.traceability_tracebatch
    ADD CONSTRAINT traceability_traceba_created_by_id_89cf82b4_fk_accounts_ FOREIGN KEY (created_by_id) REFERENCES public.accounts_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: traceability_tracebatch traceability_traceba_listing_id_4f896acc_fk_marketpla; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.traceability_tracebatch
    ADD CONSTRAINT traceability_traceba_listing_id_4f896acc_fk_marketpla FOREIGN KEY (listing_id) REFERENCES public.marketplace_producelisting(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: traceability_tracebatch traceability_tracebatch_farmer_id_46762bfc_fk_farmers_farmer_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.traceability_tracebatch
    ADD CONSTRAINT traceability_tracebatch_farmer_id_46762bfc_fk_farmers_farmer_id FOREIGN KEY (farmer_id) REFERENCES public.farmers_farmer(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: traceability_tracebatch traceability_tracebatch_order_id_f47421cf_fk_orders_order_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.traceability_tracebatch
    ADD CONSTRAINT traceability_tracebatch_order_id_f47421cf_fk_orders_order_id FOREIGN KEY (order_id) REFERENCES public.orders_order(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: traceability_tracebatch traceability_tracebatch_unit_id_8115be81_fk_commodities_unit_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.traceability_tracebatch
    ADD CONSTRAINT traceability_tracebatch_unit_id_8115be81_fk_commodities_unit_id FOREIGN KEY (unit_id) REFERENCES public.commodities_unit(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: traceability_traceevent traceability_traceev_batch_id_53175bd9_fk_traceabil; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.traceability_traceevent
    ADD CONSTRAINT traceability_traceev_batch_id_53175bd9_fk_traceabil FOREIGN KEY (batch_id) REFERENCES public.traceability_tracebatch(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: traceability_traceevent traceability_traceev_recorded_by_id_433d1d3f_fk_accounts_; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.traceability_traceevent
    ADD CONSTRAINT traceability_traceev_recorded_by_id_433d1d3f_fk_accounts_ FOREIGN KEY (recorded_by_id) REFERENCES public.accounts_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- PostgreSQL database dump complete
--


