@isTest(SeeAllData=true)
private class TX_GuidedQuoteBuilderTest {
    private class OkMock implements HttpCalloutMock {
        public String lastBody;
        public HttpResponse respond(HttpRequest req) {
            lastBody = req.getBody();
            HttpResponse r = new HttpResponse();
            r.setStatusCode(201);
            r.setBody('{"isSuccess":true,"salesTransactionId":"0Q0000000000001AAA","errorResponse":[]}');
            return r;
        }
    }
    private class FailMock implements HttpCalloutMock {
        public HttpResponse respond(HttpRequest req) {
            HttpResponse r = new HttpResponse();
            r.setStatusCode(201);
            r.setBody('{"isSuccess":false,"errorResponse":[{"message":"boom"}]}');
            return r;
        }
    }

    private static TX_GuidedQuoteBuilder.Request req(String needs) {
        Opportunity o = [SELECT Id FROM Opportunity WHERE IsClosed = false LIMIT 1];
        TX_GuidedQuoteBuilder.Request r = new TX_GuidedQuoteBuilder.Request();
        r.opportunityId = o.Id; r.needs = needs; r.ciamQuantity = 300; r.drsQuantity = 1;
        r.termMonths = 36; r.startDate = Date.today();
        return r;
    }

    @isTest static void bundlePath() {
        OkMock m = new OkMock();
        Test.setMock(HttpCalloutMock.class, m);
        Test.startTest();
        List<TX_GuidedQuoteBuilder.Result> res = TX_GuidedQuoteBuilder.build(new List<TX_GuidedQuoteBuilder.Request>{ req('Identity;Fraud;IDV') });
        Test.stopTest();
        System.assert(res[0].success, res[0].message);
        System.assert(m.lastBody.contains('QuoteLineRelationship'), 'bundle relationships expected');
        System.assert(m.lastBody.contains('"IncludedInBundlePrice"'), 'Orchestration is included in the bundle price in the catalog');
        System.assert(m.lastBody.contains('RLM_TermMonths__c'));
    }

    @isTest static void standalonePaths() {
        Test.setMock(HttpCalloutMock.class, new OkMock());
        Test.startTest();
        TX_GuidedQuoteBuilder.Result a = TX_GuidedQuoteBuilder.buildOne(req('Identity;Agent'));
        TX_GuidedQuoteBuilder.Result b = TX_GuidedQuoteBuilder.buildOne(req('Fraud'));
        Test.stopTest();
        System.assert(a.success, a.message);
        System.assert(b.success, b.message);
    }

    @isTest static void validationAndFailure() {
        Test.setMock(HttpCalloutMock.class, new FailMock());
        Test.startTest();
        System.assertEquals(false, TX_GuidedQuoteBuilder.buildOne(req('')).success);
        System.assertEquals(false, TX_GuidedQuoteBuilder.buildOne(req('IDV')).success);
        System.assertEquals(false, TX_GuidedQuoteBuilder.buildOne(req('Identity')).success);
        Test.stopTest();
    }
}