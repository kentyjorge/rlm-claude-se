@IsTest(SeeAllData=true)
private class AX_SyncQuoteClausesTest {

    // Uses the org's real Axonius clause library (clauses can only be activated in a Draft clause set,
    // which a test cannot set up). All other records are created here and rolled back after the test.
    static void setup() {
        Product2 svc = new Product2(Name = 'AX Test Services', ProductCode = 'AXT-SVC', Family = 'Services', IsActive = true);
        insert svc;
        insert new PricebookEntry(Pricebook2Id = Test.getStandardPricebookId(), Product2Id = svc.Id, UnitPrice = 100, IsActive = true);
        Account a = new Account(Name = 'AX Clause Test');
        insert a;
        insert new Opportunity(Name = 'AX Clause Test', AccountId = a.Id, StageName = 'Prospecting',
                               CloseDate = Date.today(), Pricebook2Id = Test.getStandardPricebookId());
    }

    static Quote newQuote(String terms) {
        setup();
        Opportunity o = [SELECT Id FROM Opportunity WHERE Name = 'AX Clause Test' ORDER BY CreatedDate DESC LIMIT 1];
        Quote q = new Quote(Name = 'AX Clause Test Quote', OpportunityId = o.Id, Pricebook2Id = Test.getStandardPricebookId());
        insert q;
        q.RLM_Payment_Terms__c = terms;
        update q;
        AX_SyncQuoteClauses.sync(new Set<Id>{ q.Id });
        return q;
    }

    static Set<String> clauses(Id quoteId) {
        Set<String> s = new Set<String>();
        for (QuoteClause qc : [SELECT Name FROM QuoteClause WHERE QuoteId = :quoteId]) s.add(qc.Name);
        return s;
    }

    @IsTest
    static void defaultsAndCheckboxes() {
        Test.startTest();
        Quote q = newQuote('Net 30');
        System.assert(clauses(q.Id).contains(AX_SyncQuoteClauses.SEC), 'Data Security always added');
        System.assert(clauses(q.Id).contains(AX_SyncQuoteClauses.N30), 'Net 30 added');
        System.assert(!clauses(q.Id).contains(AX_SyncQuoteClauses.LOL), 'Limitation not added yet');

        q.Include_Limitation_Clause__c = true;
        q.Auto_Renewal_Clause__c = true;
        update q;
        AX_SyncQuoteClauses.sync(new Set<Id>{ q.Id });
        AX_SyncQuoteClauses.sync(new Set<Id>{ q.Id }); // second run must not duplicate
        Test.stopTest();

        System.assert(clauses(q.Id).contains(AX_SyncQuoteClauses.LOL));
        System.assert(clauses(q.Id).contains(AX_SyncQuoteClauses.AR));
        System.assertEquals(4, [SELECT COUNT() FROM QuoteClause WHERE QuoteId = :q.Id], 'No duplicates');
    }

    @IsTest
    static void paymentTermsSwap() {
        Test.startTest();
        Quote q = newQuote('Net 30');
        q.RLM_Payment_Terms__c = 'Net 45';
        update q;
        AX_SyncQuoteClauses.syncFromFlow(new List<Id>{ q.Id });
        Test.stopTest();
        System.assert(clauses(q.Id).contains(AX_SyncQuoteClauses.N45), 'Net 45 added');
        System.assert(!clauses(q.Id).contains(AX_SyncQuoteClauses.N30), 'Auto-added Net 30 removed');
    }

    @IsTest
    static void handAddedClauseIsKept() {
        Test.startTest();
        Quote q = newQuote('Net 60');
        DocumentClause n30 = [SELECT Id, Name, Content FROM DocumentClause WHERE Name = :AX_SyncQuoteClauses.N30 AND Status = 'Active' LIMIT 1];
        insert new QuoteClause(Name = n30.Name, DocumentClauseId = n30.Id, QuoteId = q.Id, ClauseContent = n30.Content, Reason = 'Added by rep');
        AX_SyncQuoteClauses.sync(new Set<Id>{ q.Id });
        Test.stopTest();
        System.assert(clauses(q.Id).contains(AX_SyncQuoteClauses.N30), 'Hand-added Net 30 kept on a Net 60 quote');
    }

    @IsTest
    static void servicesLineAddsProfessionalServices() {
        Test.startTest();
        Quote q = newQuote('Net 30');
        PricebookEntry pbe = [SELECT Id, Product2Id FROM PricebookEntry WHERE Product2.ProductCode = 'AXT-SVC' ORDER BY CreatedDate DESC LIMIT 1];
        insert new QuoteLineItem(QuoteId = q.Id, Product2Id = pbe.Product2Id, PricebookEntryId = pbe.Id, Quantity = 1, UnitPrice = 100);
        AX_SyncQuoteClauses.sync(new Set<Id>{ q.Id });
        Test.stopTest();
        System.assert(clauses(q.Id).contains(AX_SyncQuoteClauses.PS), 'Professional Services added');
    }
}