import json, html
def esc(s): return html.escape(s, quote=True)
def opts(lst): return esc(json.dumps(lst))
DEAL=[{"value":"New","label":"New customer","description":"First Transmit purchase for this account.","icon":"utility:new"},
      {"value":"Expansion","label":"Expansion","description":"Add to an existing Transmit subscription.","icon":"utility:add","badge":"Coming soon","disabled":True},
      {"value":"Renewal","label":"Renewal","description":"Renew an existing Transmit subscription.","icon":"utility:refresh","badge":"Coming soon","disabled":True}]
NEED=[{"value":"Identity","label":"Customer Identity","description":"Passwordless login, CIAM and journey orchestration.","icon":"utility:user"},
      {"value":"Fraud","label":"Fraud & Account Takeover","description":"Real-time fraud, bot and account takeover detection.","icon":"utility:shield"},
      {"value":"IDV","label":"Identity Verification","description":"Document and selfie verification at onboarding.","icon":"utility:identity"},
      {"value":"Agent","label":"AI Agent Traffic","description":"Detect, verify and govern AI agent traffic.","icon":"utility:einstein"}]
TERM=[{"value":"12","label":"12 months","description":"Non-standard term: needs Sales Leader approval.","icon":"utility:date_input"},
      {"value":"24","label":"24 months","description":"Non-standard term: needs Sales Leader approval.","icon":"utility:date_input"},
      {"value":"36","label":"36 months","description":"Standard Transmit term.","icon":"utility:date_input","badge":"Standard"}]

def card(name,label,help_,optsConst,var,multi):
    return f'''        <fields>
            <name>{name}</name>
            <extensionName>c:txCardSelector</extensionName>
            <fieldType>ComponentInstance</fieldType>
            <inputParameters><name>label</name><value><stringValue>{esc(label)}</stringValue></value></inputParameters>
            <inputParameters><name>helpText</name><value><stringValue>{esc(help_)}</stringValue></value></inputParameters>
            <inputParameters><name>optionsJson</name><value><elementReference>{optsConst}</elementReference></value></inputParameters>
            <inputParameters><name>multiSelect</name><value><booleanValue>{'true' if multi else 'false'}</booleanValue></value></inputParameters>
            <inputParameters><name>required</name><value><booleanValue>true</booleanValue></value></inputParameters>
            <inputParameters><name>value</name><value><elementReference>{var}</elementReference></value></inputParameters>
            <inputsOnNextNavToAssocScrn>UseStoredValues</inputsOnNextNavToAssocScrn>
            <isRequired>true</isRequired>
            <outputParameters><assignToReference>{var}</assignToReference><name>value</name></outputParameters>
            <storeOutputAutomatically>false</storeOutputAutomatically>
        </fields>
'''
def disp(name,text):
    return f'''        <fields>
            <name>{name}</name>
            <fieldText>{esc(text)}</fieldText>
            <fieldType>DisplayText</fieldType>
        </fields>
'''
def num(name,label,default,help_,visibleIf=None,required=True):
    d=f'            <defaultValue><elementReference>{default}</elementReference></defaultValue>\n' if default else ''
    v=(f'''            <visibilityRule>
                <conditionLogic>and</conditionLogic>
                <conditions>
                    <leftValueReference>{visibleIf}</leftValueReference>
                    <operator>EqualTo</operator>
                    <rightValue><booleanValue>true</booleanValue></rightValue>
                </conditions>
            </visibilityRule>
''' if visibleIf else '')
    return f'''        <fields>
            <name>{name}</name>
            <dataType>Number</dataType>
{d}            <fieldText>{esc(label)}</fieldText>
            <fieldType>InputField</fieldType>
            <helpText>{esc(help_)}</helpText>
            <inputsOnNextNavToAssocScrn>UseStoredValues</inputsOnNextNavToAssocScrn>
            <isRequired>{'true' if required else 'false'}</isRequired>
            <scale>0</scale>
{v}        </fields>
'''
def screen(name,label,fields,target=None,back=True,finish=False,nextLabel=None):
    c=f'''        <connector><targetReference>{target}</targetReference></connector>
''' if target else ''
    nl=f'        <nextOrFinishButtonLabel>{esc(nextLabel)}</nextOrFinishButtonLabel>\n' if nextLabel else ''
    return f'''    <screens>
        <name>{name}</name>
        <label>{esc(label)}</label>
        <locationX>0</locationX>
        <locationY>0</locationY>
        <allowBack>{'true' if back else 'false'}</allowBack>
        <allowFinish>true</allowFinish>
        <allowPause>false</allowPause>
{c}{''.join(fields)}{nl}        <showFooter>true</showFooter>
        <showHeader>true</showHeader>
    </screens>
'''
def decision(name,label,rules,default):
    r=''
    for rn,left,op,rv,target in rules:
        r+=f'''        <rules>
            <name>{rn}</name>
            <conditionLogic>and</conditionLogic>
            <conditions>
                <leftValueReference>{left}</leftValueReference>
                <operator>{op}</operator>
                <rightValue>{rv}</rightValue>
            </conditions>
            <connector><targetReference>{target}</targetReference></connector>
            <label>{rn.replace('_',' ')}</label>
        </rules>
'''
    return f'''    <decisions>
        <name>{name}</name>
        <label>{esc(label)}</label>
        <locationX>0</locationX>
        <locationY>0</locationY>
        <defaultConnector><targetReference>{default}</targetReference></defaultConnector>
        <defaultConnectorLabel>Default</defaultConnectorLabel>
{r}    </decisions>
'''
def fx(name,t,expr,scale=None):
    s=f'        <scale>{scale}</scale>\n' if scale is not None else ''
    return f'''    <formulas>
        <name>{name}</name>
        <dataType>{t}</dataType>
        <expression>{esc(expr)}</expression>
{s}    </formulas>
'''
def const(name,val):
    return f'''    <constants>
        <name>{name}</name>
        <dataType>String</dataType>
        <value><stringValue>{val}</stringValue></value>
    </constants>
'''
def var(name,t,default=None,inp=False):
    d=''
    if default is not None:
        k={'String':'stringValue','Boolean':'booleanValue','Number':'numberValue'}[t]
        d=f'        <value><{k}>{default}</{k}></value>\n'
    sc='        <scale>0</scale>\n' if t=='Number' else ''
    return f'''    <variables>
        <name>{name}</name>
        <dataType>{t}</dataType>
        <isCollection>false</isCollection>
        <isInput>{'true' if inp else 'false'}</isInput>
        <isOutput>false</isOutput>
{sc}{d}    </variables>
'''
B='<booleanValue>true</booleanValue>'
X=[]
X.append('<?xml version="1.0" encoding="UTF-8"?>\n<Flow xmlns="http://soap.sforce.com/2006/04/metadata">\n    <apiVersion>65.0</apiVersion>\n')
X.append('''    <actionCalls>
        <name>Build_Quote</name>
        <label>Build Quote</label>
        <locationX>0</locationX>
        <locationY>0</locationY>
        <actionName>TX_GuidedQuoteBuilder</actionName>
        <actionType>apex</actionType>
        <connector><targetReference>Update_Opportunity_Type</targetReference></connector>
        <flowTransactionModel>CurrentTransaction</flowTransactionModel>
        <inputParameters><name>opportunityId</name><value><elementReference>recordId</elementReference></value></inputParameters>
        <inputParameters><name>needs</name><value><elementReference>varNeeds</elementReference></value></inputParameters>
        <inputParameters><name>ciamQuantity</name><value><elementReference>fmlCiamQty</elementReference></value></inputParameters>
        <inputParameters><name>drsQuantity</name><value><elementReference>fmlDrsQty</elementReference></value></inputParameters>
        <inputParameters><name>termMonths</name><value><elementReference>fmlTermMonths</elementReference></value></inputParameters>
        <inputParameters><name>startDate</name><value><elementReference>Start_Date</elementReference></value></inputParameters>
        <outputParameters><assignToReference>varQuoteId</assignToReference><name>quoteId</name></outputParameters>
        <outputParameters><assignToReference>varSuccess</assignToReference><name>success</name></outputParameters>
        <outputParameters><assignToReference>varMessage</assignToReference><name>message</name></outputParameters>
    </actionCalls>
''')
X.append(const('cDealOptions',opts(DEAL))+const('cNeedOptions',opts(NEED))+const('cTermOptions',opts(TERM)))
X.append(decision('Is_Closed','Is Closed',[('Closed','Get_Opportunity.IsClosed','EqualTo',B,'Scr_Closed')],'Scr_Deal_Type'))
X.append(decision('Needs_Volume','Needs Volume',[('Volume','fmlNeedsVolume','EqualTo',B,'Scr_Volume')],'Scr_Term'))
X.append(decision('Quote_Built','Quote Built',[('Built','varSuccess','EqualTo',B,'Scr_Result')],'Scr_Error'))
X.append('    <description>Transmit guided selling from the opportunity: deal type, need, scale, fraud volume and term on selectable cards. Builds a priced Transmit quote in one step.</description>\n    <environments>Default</environments>\n')
F=''
F+=fx('fmlHasIdentity','Boolean','CONTAINS({!varNeeds}, "Identity")')
F+=fx('fmlHasFraud','Boolean','CONTAINS({!varNeeds}, "Fraud")')
F+=fx('fmlNeedsVolume','Boolean','OR({!fmlHasIdentity}, {!fmlHasFraud})')
F+=fx('fmlMau','Number','IF({!fmlHasIdentity}, BLANKVALUE({!Monthly_Active_Users}, 100000), 0)',0)
F+=fx('fmlCiamQty','Number','MAX(1, CEILING({!fmlMau} / 1000))',0)
F+=fx('fmlDefaultLogins','Number','IF({!fmlHasIdentity}, BLANKVALUE({!Monthly_Active_Users}, 100000) * 5, 10000000)',0)
F+=fx('fmlLogins','Number','IF({!fmlHasFraud}, BLANKVALUE({!Logins_per_Month}, {!fmlDefaultLogins}), 0)',0)
F+=fx('fmlDrsQty','Number','MAX(1, CEILING({!fmlLogins} / 10000000))',0)
F+=fx('fmlTermMonths','Number','VALUE(BLANKVALUE({!varTerm}, "36"))',0)
F+=fx('fmlEndDate','Date','ADDMONTHS({!Start_Date}, {!fmlTermMonths}) - 1')
F+=fx('fmlOppType','String','CASE({!varDealType}, "Expansion", "Add-On Business", "Renewal", "Existing Business", "New Business")')
F+=fx('fmlTier','String','IF({!fmlCiamQty} >= 500, "30% volume tier", IF({!fmlCiamQty} >= 250, "20% volume tier", IF({!fmlCiamQty} >= 125, "10% volume tier", "list price")))')
bom=('"<p><b>Quote for " & {!Get_Opportunity.Name} & "</b><br/>" & TEXT({!fmlTermMonths}) & " months, " & TEXT({!Start_Date}) & " to " & TEXT({!fmlEndDate}) & "</p><p>"'
     ' & IF(AND({!fmlHasIdentity}, {!fmlHasFraud}), "&#8226; <b>Mosaic Identity + Fraud Starter</b> bundle<br/>", "")'
     ' & IF({!fmlHasIdentity}, "&#8226; Mosaic B2C CIAM x " & TEXT({!fmlCiamQty}) & " (" & TEXT({!fmlMau}) & " MAU, " & {!fmlTier} & ")<br/>&#8226; Mosaic Orchestration (included, $0)<br/>", "")'
     ' & IF({!fmlHasFraud}, "&#8226; Detection &amp; Response Core x " & TEXT({!fmlDrsQty}) & " (" & TEXT({!fmlLogins}) & " logins/month)<br/>", "")'
     ' & IF(CONTAINS({!varNeeds}, "IDV"), "&#8226; Identity Verification x 10,000 checks<br/>", "")'
     ' & IF(CONTAINS({!varNeeds}, "Agent"), "&#8226; Agent Intelligence (Low traffic tier)<br/>", "")'
     ' & IF(OR({!fmlHasIdentity}, {!fmlHasFraud}), "&#8226; Mosaic Platform Fee (tops each year up to $100K)<br/>&#8226; Support Plan (Basic, 20% of subscription, $18K minimum)", "")'
     ' & "</p>" & IF({!fmlTermMonths} < 36, "<p><b>Non-standard term:</b> this quote will need Sales Leader approval.</p>", "")')
F+=fx('fmlBom','String',bom)
X.append(F)
X.append('''    <interviewLabel>Transmit Guided Quote {!$Flow.CurrentDateTime}</interviewLabel>
    <label>Transmit Guided Quote</label>
    <processMetadataValues><name>BuilderType</name><value><stringValue>LightningFlowBuilder</stringValue></value></processMetadataValues>
    <processMetadataValues><name>CanvasMode</name><value><stringValue>AUTO_LAYOUT_CANVAS</stringValue></value></processMetadataValues>
    <processMetadataValues><name>OriginBuilderType</name><value><stringValue>LightningFlowBuilder</stringValue></value></processMetadataValues>
    <processType>Flow</processType>
    <recordLookups>
        <name>Get_Opportunity</name>
        <label>Get Opportunity</label>
        <locationX>0</locationX>
        <locationY>0</locationY>
        <assignNullValuesIfNoRecordsFound>false</assignNullValuesIfNoRecordsFound>
        <connector><targetReference>Is_Closed</targetReference></connector>
        <filterLogic>and</filterLogic>
        <filters><field>Id</field><operator>EqualTo</operator><value><elementReference>recordId</elementReference></value></filters>
        <getFirstRecordOnly>true</getFirstRecordOnly>
        <object>Opportunity</object>
        <storeOutputAutomatically>true</storeOutputAutomatically>
    </recordLookups>
    <recordUpdates>
        <name>Update_Opportunity_Type</name>
        <label>Update Opportunity Type</label>
        <locationX>0</locationX>
        <locationY>0</locationY>
        <connector><targetReference>Quote_Built</targetReference></connector>
        <filterLogic>and</filterLogic>
        <filters><field>Id</field><operator>EqualTo</operator><value><elementReference>recordId</elementReference></value></filters>
        <inputAssignments><field>Type</field><value><elementReference>fmlOppType</elementReference></value></inputAssignments>
        <object>Opportunity</object>
    </recordUpdates>
''')
S=''
S+=screen('Scr_Closed','Opportunity Closed',[disp('dClosed','<p><b>This opportunity is closed.</b> Reopen it before building a Transmit quote.</p>')],back=False)
S+=screen('Scr_Deal_Type','Transmit Guided Quote: Deal Type',[disp('dIntro','<p>Building a Transmit quote for <b>{!Get_Opportunity.Name}</b>.</p>'),card('cardDeal','What kind of deal is this?','','cDealOptions','varDealType',False)],'Scr_Need',back=False)
S+=screen('Scr_Need','Transmit Guided Quote: Need',[card('cardNeed','What are they trying to solve?','Select everything that applies. Identity and Fraud together recommend the Mosaic Identity + Fraud Starter bundle.','cNeedOptions','varNeeds',True)],'Needs_Volume')
S+=screen('Scr_Volume','Transmit Guided Quote: Volume',[
 num('Monthly_Active_Users','How many monthly active users?','cDefaultMau','CIAM is priced per 1,000 MAU, with volume tiers at 125K, 250K and 500K. Orchestration is included at $0.','fmlHasIdentity',True),
 num('Logins_per_Month','Roughly how many logins per month?',None,'Leave blank to use 5 logins per user per month. Detection & Response Core is priced per 10M login events.','fmlHasFraud',False)],'Scr_Term')
S+=screen('Scr_Term','Transmit Guided Quote: Term',[card('cardTerm','How long is the term?','','cTermOptions','varTerm',False),
 '''        <fields>
            <name>Start_Date</name>
            <dataType>Date</dataType>
            <defaultValue><elementReference>$Flow.CurrentDate</elementReference></defaultValue>
            <fieldText>Start date</fieldText>
            <fieldType>InputField</fieldType>
            <inputsOnNextNavToAssocScrn>UseStoredValues</inputsOnNextNavToAssocScrn>
            <isRequired>true</isRequired>
        </fields>
'''],'Scr_Confirm')
S+=screen('Scr_Confirm','Transmit Guided Quote: Confirm',[disp('dBom','{!fmlBom}')],'Build_Quote',nextLabel='Build Quote')
S+=screen('Scr_Result','Transmit Guided Quote: Created',[disp('dResult','<p><b>Quote created.</b> {!varMessage}</p><p><a href="/lightning/r/Quote/{!varQuoteId}/view" target="_self">Open the quote</a></p>')],back=False)
S+=screen('Scr_Error','Transmit Guided Quote: Error',[disp('dError','<p><b>The quote could not be created.</b></p><p>{!varMessage}</p>')],back=True)
X.append(S)
X.append('''    <start>
        <locationX>0</locationX>
        <locationY>0</locationY>
        <connector><targetReference>Get_Opportunity</targetReference></connector>
    </start>
    <status>Active</status>
''')
V=''
V+=var('cDefaultMau','Number','100000')
V+=var('recordId','String',None,True)
V+=var('varDealType','String','New')
V+=var('varMessage','String')
V+=var('varNeeds','String')
V+='''    <variables>
        <name>varQuoteId</name>
        <dataType>String</dataType>
        <isCollection>false</isCollection>
        <isInput>false</isInput>
        <isOutput>false</isOutput>
    </variables>
'''
V+=var('varSuccess','Boolean','false')
V+=var('varTerm','String','36')
X.append(V)
X.append('</Flow>\n')
open('force-app/main/default/flows/TX_Guided_Quote.flow-meta.xml','w').write(''.join(X))
print('ok')
