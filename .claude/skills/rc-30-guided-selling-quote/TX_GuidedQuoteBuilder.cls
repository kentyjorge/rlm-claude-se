/**
 * Transmit Guided Quote: builds a priced Transmit quote on an opportunity in one
 * Place Sales Transaction call. Called by the screen flow TX_Guided_Quote.
 *
 * Needs (semicolon list): Identity; Fraud; IDV; Agent
 *   Identity + Fraud  -> Mosaic Identity + Fraud Starter bundle with components
 *   Identity only     -> CIAM, Orchestration, Platform Fee, Support
 *   Fraud only        -> DRS Core, Platform Fee, Support
 *   IDV / Agent       -> added on top (as bundle components when in the bundle)
 */
public with sharing class TX_GuidedQuoteBuilder {

    public class Request {
        @InvocableVariable(required=true label='Opportunity Id') public Id opportunityId;
        @InvocableVariable(required=true label='Needs (semicolon list: Identity;Fraud;IDV;Agent)') public String needs;
        @InvocableVariable(label='CIAM quantity (per 1K MAU)') public Decimal ciamQuantity;
        @InvocableVariable(label='DRS Core quantity (per 10M logins)') public Decimal drsQuantity;
        @InvocableVariable(required=true label='Term (months)') public Integer termMonths;
        @InvocableVariable(required=true label='Start date') public Date startDate;
    }

    public class Result {
        @InvocableVariable(label='Quote Id') public Id quoteId;
        @InvocableVariable(label='Success') public Boolean success;
        @InvocableVariable(label='Message') public String message;
    }

    @TestVisible static final String BUNDLE = 'MSC-BNDL-STARTER';
    @TestVisible static final Id TERM_PSM = '0jPWt000000UYIoMAO';

    @InvocableMethod(label='Build Transmit Guided Quote' description='Creates a priced Transmit quote on the opportunity from the guided selling answers.' category='Transmit')
    public static List<Result> build(List<Request> requests) {
        List<Result> out = new List<Result>();
        for (Request r : requests) out.add(buildOne(r));
        return out;
    }

    @TestVisible
    static Result buildOne(Request r) {
        Result res = new Result();
        res.success = false;
        try {
            Set<String> needs = new Set<String>();
            for (String n : (r.needs == null ? '' : r.needs).split(';')) if (String.isNotBlank(n)) needs.add(n.trim());
            if (needs.isEmpty()) { res.message = 'Select at least one need.'; return res; }

            Boolean identity = needs.contains('Identity');
            Boolean fraud = needs.contains('Fraud');
            Integer ciamQty = Math.max(1, (r.ciamQuantity == null ? 100 : r.ciamQuantity).round(System.RoundingMode.CEILING).intValue());
            Integer drsQty = Math.max(1, (r.drsQuantity == null ? 1 : r.drsQuantity).round(System.RoundingMode.CEILING).intValue());

            // ordered list of [code, qty]
            List<Object[]> lines = new List<Object[]>();
            if (identity) { lines.add(new Object[]{'MSC-001', ciamQty}); lines.add(new Object[]{'MSC-ORCH', 1}); }
            if (fraud) lines.add(new Object[]{'MSC-DRS', drsQty});
            if (needs.contains('IDV')) lines.add(new Object[]{'MSC-IDV', 10000});
            if (needs.contains('Agent')) lines.add(new Object[]{'MSC-AGENT', 1});
            if (identity || fraud) { lines.add(new Object[]{'MSC-PLAT', 1}); lines.add(new Object[]{'MSC-SUP', 1}); }
            if (lines.isEmpty()) { res.message = 'Identity Verification and AI Agent Traffic need Customer Identity or Fraud & Account Takeover.'; return res; }
            Boolean useBundle = identity && fraud;

            Opportunity opp = [SELECT Id, Name FROM Opportunity WHERE Id = :r.opportunityId];
            Id stdPb = Test.isRunningTest() ? Test.getStandardPricebookId() : [SELECT Id FROM Pricebook2 WHERE IsStandard = true LIMIT 1].Id;

            Set<String> codes = new Set<String>{ BUNDLE };
            for (Object[] l : lines) codes.add((String) l[0]);
            Map<String, PricebookEntry> pbe = new Map<String, PricebookEntry>();
            for (PricebookEntry e : [SELECT Id, Product2Id, Product2.ProductCode FROM PricebookEntry
                                     WHERE Pricebook2Id = :stdPb AND ProductSellingModelId = :TERM_PSM AND IsActive = true
                                     AND Product2.ProductCode IN :codes]) {
                pbe.put(e.Product2.ProductCode, e);
            }
            Map<String, ProductRelatedComponent> prc = new Map<String, ProductRelatedComponent>();
            if (useBundle) {
                for (ProductRelatedComponent c : [SELECT Id, ChildProduct.ProductCode, ProductRelationshipTypeId, QuantityScaleMethod, DoesBundlePriceIncludeChild FROM ProductRelatedComponent
                                                  WHERE ParentProduct.ProductCode = :BUNDLE]) {
                    prc.put(c.ChildProduct.ProductCode, c);
                }
            }

            Date startD = r.startDate == null ? Date.today() : r.startDate;
            Date endD = startD.addMonths(r.termMonths).addDays(-1);

            List<Object> records = new List<Object>();
            records.add(rec('refQuote', new Map<String, Object>{
                'attributes' => new Map<String, Object>{ 'type' => 'Quote', 'method' => 'POST' },
                'Name' => ('Transmit - ' + opp.Name).left(255),
                'OpportunityId' => opp.Id,
                'Pricebook2Id' => stdPb,
                'StartDate' => String.valueOf(startD),
                'RLM_TermMonths__c' => r.termMonths,
                'RLM_EndDate__c' => String.valueOf(endD)
            }));
            if (useBundle) records.add(lineRec('refBundle', pbe.get(BUNDLE), 1, startD, endD));
            Integer i = 0;
            for (Object[] l : lines) {
                i++;
                String code = (String) l[0];
                String ref = 'refL' + i;
                if (!pbe.containsKey(code)) throw new GuidedQuoteException('No active Term Annual price for ' + code + '.');
                records.add(lineRec(ref, pbe.get(code), (Integer) l[1], startD, endD));
                if (useBundle && prc.containsKey(code)) {
                    ProductRelatedComponent c = prc.get(code);
                    Map<String, Object> rel = new Map<String, Object>{
                        'attributes' => new Map<String, Object>{ 'type' => 'QuoteLineRelationship', 'method' => 'POST' },
                        'MainQuoteLineId' => '@{refBundle.id}',
                        'AssociatedQuoteLineId' => '@{' + ref + '.id}',
                        'ProductRelatedComponentId' => c.Id,
                        'ProductRelationshipTypeId' => c.ProductRelationshipTypeId,
                        'AssociatedQuoteLinePricing' => c.DoesBundlePriceIncludeChild == true ? 'IncludedInBundlePrice' : 'NotIncludedInBundlePrice'
                    };
                    // Copy the catalog's scaling, like the native UI. Blank scaling keeps the child quantity editable.
                    if (String.isNotBlank(c.QuantityScaleMethod)) rel.put('AssociatedQuantScaleMethod', c.QuantityScaleMethod);
                    records.add(rec('refR' + i, rel));
                }
            }

            Map<String, Object> body = new Map<String, Object>{
                'pricingPref' => 'Force',
                'catalogRatesPref' => 'Skip',
                'configurationPref' => new Map<String, Object>{
                    'configurationMethod' => 'Skip',
                    'configurationOptions' => new Map<String, Object>{
                        'validateProductCatalog' => true, 'validateAmendRenewCancel' => true,
                        'executeConfigurationRules' => true, 'addDefaultConfiguration' => false }
                },
                'graph' => new Map<String, Object>{ 'graphId' => 'txGuidedQuote', 'records' => records }
            };

            HttpResponse http = RevConnectCallout.postRev('sales-transaction/actions/place', JSON.serialize(body));
            Map<String, Object> resp = (Map<String, Object>) JSON.deserializeUntyped(http.getBody());
            if (http.getStatusCode() >= 300 || resp.get('isSuccess') != true) {
                res.message = 'The quote could not be created: ' + http.getBody().left(800);
                return res;
            }
            res.quoteId = (Id) resp.get('salesTransactionId');
            res.success = true;
            res.message = 'Quote created' + (useBundle ? ' with the Mosaic Identity + Fraud Starter bundle.' : '.');
        } catch (Exception e) {
            res.message = 'The quote could not be created: ' + e.getMessage();
        }
        return res;
    }

    static Map<String, Object> rec(String ref, Map<String, Object> record) {
        return new Map<String, Object>{ 'referenceId' => ref, 'record' => record };
    }

    static Map<String, Object> lineRec(String ref, PricebookEntry e, Integer qty, Date s, Date en) {
        return rec(ref, new Map<String, Object>{
            'attributes' => new Map<String, Object>{ 'type' => 'QuoteLineItem', 'method' => 'POST' },
            'QuoteId' => '@{refQuote.id}',
            'Product2Id' => e.Product2Id,
            'PricebookEntryId' => e.Id,
            'Quantity' => qty,
            'StartDate' => String.valueOf(s),
            'EndDate' => String.valueOf(en),
            'PeriodBoundary' => 'Anniversary',
            'BillingFrequency' => 'Annual'
        });
    }

    public class GuidedQuoteException extends Exception {}
}