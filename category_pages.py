"""Sarkari Jobs by Category: /category/<slug>/ pages + /category/ hub.

Called from generate_all.py (build_category_pages) after the detail pages are
on disk. Each job is put in a category by reading its own text (title,
organization, post name, qualification); one job can sit in many categories.
A category with no open job still gets a page with guide text (about the
category, eligibility, selection, FAQ) so it can be indexed and fills up on
its own when a matching notification arrives. No counts, dates or salaries
are written here except the real number of matching jobs.
"""
import json
import re

# slug, name, icon, regex (matched on title + org + post + qualification),
# recruiters, typical posts, eligibility, selection
CATEGORIES = [
    ('railway-jobs', 'Railway Jobs', '🚆', r'\brailways?\b|\bRRB\b|\bRRC\b|\bIRCTC\b|\bRPF\b|\bRVNL\b|\bIRCON\b|\bRITES\b|\bKonkan\b',
     'Railway Recruitment Boards (RRB), Railway Recruitment Cells (RRC), RPF and railway PSUs like IRCTC, RITES, IRCON',
     'Assistant Loco Pilot, Technician, Group D, NTPC (clerk, station master, goods guard), Junior Engineer, RPF Constable and Apprentice',
     '10th + ITI for apprentice and Group D posts, 12th or graduation for NTPC posts, diploma or B.Tech for JE posts',
     'Computer based test, followed by physical test (for some posts), document verification and medical test'),
    ('bank-jobs', 'Bank Jobs', '🏦', r'\bbank\b|\bIBPS\b|\bSBI\b|\bRBI\b|\bNABARD\b|\bSIDBI\b|\bEXIM\b',
     'IBPS, SBI, RBI, NABARD, regional rural banks and public sector banks',
     'Probationary Officer, Clerk, Specialist Officer, Office Assistant, Assistant Manager',
     'Graduation in any subject for most PO and clerk posts; professional degree for specialist posts',
     'Prelims, mains, interview (for officer posts) and language test where required'),
    ('police-jobs', 'Police Jobs', '👮', r'\bpolice\b|\bconstable\b|\bsub[- ]inspector\b|\bdaroga\b|\bhome guard\b',
     'State police recruitment boards, SSC (for Delhi Police and CAPF), and central armed police forces',
     'Constable, Head Constable, Sub Inspector, ASI, Driver Constable, Wireless Operator',
     '10th or 12th pass for constable posts, graduation for SI posts; height, chest and age rules apply',
     'Written exam, physical efficiency test (running), physical measurement, document check and medical'),
    ('army-jobs', 'Army Jobs', '🪖', r'\b(?:indian )?army\b|\bagniveer\b|\bterritorial army\b|\bAOC\b|\bmilitary\b',
     'Indian Army, Territorial Army, Army Ordnance Corps, army units and Army welfare bodies',
     'Agniveer, Soldier GD, Technical, Clerk, Tradesman, Group C civilian posts, Officer entries',
     '8th, 10th or 12th pass for soldier entries; graduation or engineering for officer entries',
     'Online common entrance exam, recruitment rally (physical test), medical and merit list'),
    ('teaching-jobs', 'Teaching Jobs', '🧑‍🏫', r'\bteachers?\b|\bTGT\b|\bPGT\b|\bPRT\b|\blecturer\b|\bprofessor\b|\bfaculty\b|\bshikshak\b|\bTET\b',
     'KVS, NVS, state school boards, universities, colleges and state service commissions',
     'PRT, TGT, PGT, Lecturer, Assistant Professor, Guest Faculty, Headmaster',
     'D.El.Ed or B.Ed with TET for school posts; master degree with NET/SET/Ph.D for college posts',
     'Written exam, teaching demo or interview and document verification'),
    ('ssc-jobs', 'SSC Jobs', '📝', r'\bSSC\b(?! ?Board)|Staff Selection Commission',
     'Staff Selection Commission (SSC) for central ministries and departments',
     'CGL, CHSL, MTS, GD Constable, Stenographer, JE, Selection Post, CPO (SI) and translator posts',
     '10th for MTS and GD, 12th for CHSL and stenographer, graduation for CGL and CPO',
     'Computer based exam (one or two tiers), skill or typing test where needed, and document verification'),
    ('anganwadi-jobs', 'Anganwadi Jobs', '🧒', r'anganwadi|aanganwadi|\bICDS\b|आंगनवाड़ी|\bsahayika\b|\bsevika\b',
     'State Women and Child Development departments and district ICDS offices',
     'Anganwadi Worker, Anganwadi Helper (Sahayika), Mini Anganwadi Worker, Supervisor',
     'Usually 10th or 12th pass; the applicant is often required to be a local woman resident of the village or ward',
     'Merit list from marks, sometimes with interview; no written exam in most districts'),
    ('women-govt-jobs', 'Women Govt Jobs India', '👩', r'\bfemale\b|\bwomen\b|\bmahila\b|\blady\b|anganwadi|\bASHA\b|\bANM\b|\bsahayika\b|\bsevika\b',
     'Women and Child Development departments, health missions, police (women posts) and other bodies that reserve posts for women',
     'Anganwadi Worker, ASHA, ANM, Woman Constable, Lady Supervisor, Mahila Police posts',
     'Depends on the post: 8th to graduation; many posts are only for female applicants',
     'Merit list, written exam or physical test depending on the post'),
    ('dc-rate-jobs', 'DC Rate HR Jobs', '🗂️', r'\bD\.?\s?C\.?\s*rate\b',
     'Haryana district offices and departments that hire on DC rate (contract salary fixed by the Deputy Commissioner)',
     'Clerk, Data Entry Operator, Peon, Driver, Chowkidar and other contract posts',
     'Usually 8th, 10th, 12th or graduation depending on the post',
     'Merit list or interview by the district office'),
    ('ex-serviceman-jobs', 'Ex-Serviceman Jobs', '🎖️', r'ex[- ]?service ?m[ae]n|\bESM\b|ex[- ]?army|retired (?:army|defen[cs]e|armed)',
     'Central and state departments, PSUs, banks and security agencies that reserve posts for ex-servicemen',
     'Security Guard, Supervisor, Clerk, Driver, Assistant and officer level posts',
     'Discharge book / service certificate as ex-serviceman; other rules as per the post',
     'Written exam or interview with age relaxation and reserved quota for ESM'),
    ('sports-quota-jobs', 'Sports Quota Jobs', '🏅', r'sports? quota|sports ?person|meritorious sports|\bsports\b',
     'Railways, Income Tax, CBIC, banks, police, CAPF and PSUs that recruit outstanding sports persons',
     'Clerk, Tax Assistant, Constable, Group C and Group D posts',
     'Required education plus a sports achievement at state, national or international level',
     'Sports trials, document check of sports certificates, and merit'),
    ('medical-jobs', 'Medical Jobs', '🏥', r'\bnurs(?:e|ing)\b|\bmedical\b|\bpharmacist\b|\bparamedic|\blab(?:oratory)? (?:technician|assistant)|\bANM\b|\bGNM\b|\bhealth\b|\bAYUSH\b|\bMBBS\b',
     'AIIMS, ESIC, state health departments, NHM, medical colleges and hospitals',
     'Staff Nurse, Medical Officer, Pharmacist, Lab Technician, ANM, Health Worker',
     'ANM/GNM/B.Sc Nursing, D.Pharm/B.Pharm, DMLT, MBBS or as per the post',
     'Written exam or interview, skill test for some posts, and document verification'),
    ('private-jobs', 'Private Jobs', '💼', r'\bprivate (?:limited|ltd|sector|company)\b|\bpvt\.? ?ltd\b',
     'Private companies (only openings shared with full details are listed)',
     'Executive, Associate, Engineer, Sales and support roles',
     'As given by the company',
     'As given by the company: test, interview or both'),
    ('private-govt-jobs', 'Private Govt Jobs', '🤝', r'contract(?:ual)? basis|\bon contract\b|\bcontractual\b|\boutsourc',
     'Government offices that hire on contract or through outsourcing agencies',
     'Data Entry Operator, Consultant, Project Staff, Assistant, Field Worker',
     'As given in each notification; mostly 12th, graduation or a technical qualification',
     'Interview, skill test or merit list'),
    ('no-exam-jobs', 'No Exam Jobs', '✅', r'walk[- ]?in|without (?:written )?exam|direct interview|interview only|merit[- ]?(?:basis|based|list)|\bno exam\b',
     'Hospitals, institutes, research projects, PSUs and district offices that select by interview or merit',
     'Project Staff, Medical Officer, Consultant, Apprentice, Anganwadi and contract posts',
     'As given in each notification',
     'Walk-in interview, merit list from marks, or document verification only'),
    ('army-rally-bharti', 'Army Rally Bharti', '🏃', r'\brally\b|\bagniveer\b',
     'Indian Army recruiting offices (ARO) and zonal recruiting offices',
     'Agniveer General Duty, Technical, Clerk/Store Keeper, Tradesman',
     '8th or 10th pass for tradesman and GD, 12th for technical and clerk entries',
     'Online common entrance exam, then rally: running, pull-ups, medical and document check'),
    ('navy-jobs', 'Navy Jobs', '⚓', r'\b(?:indian )?navy\b|\bnaval\b|\bINCET\b',
     'Indian Navy, naval dockyards and naval units',
     'Agniveer (SSR/MR), Sailor, Tradesman, Chargeman, Officer entries (SSC, 10+2 B.Tech)',
     '10th or 12th with science for sailor entries; graduation or B.Tech for officer entries',
     'Online exam, physical fitness test, medical and SSB interview for officers'),
    ('air-force-jobs', 'Air Force Jobs', '✈️', r'air ?force|\bIAF\b|\bAFCAT\b|agniveer ?vayu',
     'Indian Air Force and Air Force stations',
     'Agniveervayu, Group C civilian posts, Flying, Technical and Ground Duty officer entries (AFCAT)',
     '12th with Physics and Maths or diploma for Agniveervayu; graduation for AFCAT',
     'Online test, physical fitness test, adaptability test, medical, and AFSB interview for officers'),
    ('coast-guard-jobs', 'Indian Coast Guard Jobs', '🛟', r'coast ?guard|\bICG\b',
     'Indian Coast Guard',
     'Navik (General Duty / Domestic Branch), Yantrik, Assistant Commandant and civilian posts',
     '10th for Navik DB, 12th with Physics and Maths for Navik GD, diploma for Yantrik, graduation for officers',
     'Computer based test, assessment and adaptability test, physical test, medical'),
    ('assam-rifles-jobs', 'Assam Rifles Jobs', '🛡️', r'assam rifles',
     'Assam Rifles (central armed police force under MHA)',
     'Rifleman, Havildar Clerk, Warrant Officer, Technical and Tradesman posts',
     '10th or 12th pass depending on the post; trade or technical qualification for technical posts',
     'Physical standard and efficiency test, written exam, skill test and medical'),
    ('bsf-jobs', 'BSF Jobs', '🛂', r'\bBSF\b|border security force',
     'Border Security Force (BSF)',
     'Constable (GD, Tradesman), Head Constable (RO/RM), ASI, SI, Group B and C posts',
     '10th for constable, 12th or ITI for head constable, graduation or diploma for higher posts',
     'Physical tests, written exam, document check and medical'),
    ('defence-jobs', 'Defence Jobs', '🎯', r'defen[cs]e|\barmy\b|\bnavy\b|\bnaval\b|air ?force|\bBSF\b|\bCRPF\b|\bCISF\b|\bITBP\b|\bSSB\b|assam rifles|coast ?guard|\bDRDO\b|ordnance|\bMES\b|military|\bNCC\b|\bsainik\b|\bagniveer\b',
     'Army, Navy, Air Force, CAPF (BSF, CRPF, CISF, ITBP, SSB, Assam Rifles), Coast Guard, DRDO, ordnance factories and MES',
     'Agniveer, Constable, Officer entries, civilian Group B / C / D posts, scientist and technical posts',
     'From 8th pass to post graduation depending on the post',
     'Written exam, physical test, medical, and SSB interview for officer entries'),
    ('constable-jobs', 'Constable Jobs', '🚔', r'\bconstable\b|\bsipahi\b',
     'State police boards, SSC (GD), CAPF and railway police (RPF)',
     'Police Constable, GD Constable, Driver Constable, Tradesman, Head Constable',
     '10th or 12th pass with physical standards (height, chest) as per the force',
     'Written exam, physical efficiency test, physical measurement, document check and medical'),
    ('drdo-jobs', 'DRDO Jobs', '🔬', r'\bDRDO\b|defen[cs]e research',
     'Defence Research and Development Organisation (DRDO) labs and CEPTAM',
     'Scientist, JRF/RA, Apprentice, Technician, Senior Technical Assistant, Admin posts',
     'ITI, diploma, B.Sc, B.Tech or M.Tech/Ph.D depending on the post; GATE/NET for research posts',
     'Written exam (CEPTAM), interview for scientist and fellowship posts, or merit for apprentices'),
    ('doctor-jobs', 'Doctor Jobs', '🩺', r'medical officer|\bdoctors?\b|\bMBBS\b|\bspecialist\b|senior resident|junior resident|\bsurgeon\b|\bphysician\b|\bdental\b|\bBAMS\b|\bBHMS\b|\bBDS\b',
     'AIIMS, ESIC, state health services, medical colleges, NHM and railway / defence hospitals',
     'Medical Officer, Senior Resident, Junior Resident, Specialist, Dental Surgeon, AYUSH doctor',
     'MBBS / BDS / BAMS / BHMS with registration; MD/MS/DNB for specialist and senior posts',
     'Interview or walk-in interview in most cases; written exam for state medical service posts'),
    ('hospital-jobs', 'Hospital Jobs', '🏨', r'\bhospital\b|medical college|\bAIIMS\b|\bESIC\b|health cent(?:re|er)|\bCHC\b|\bPHC\b|\bNHM\b|\bPGIMER\b|\bJIPMER\b',
     'AIIMS, ESIC hospitals, district hospitals, medical colleges and NHM',
     'Staff Nurse, Lab Technician, Pharmacist, Ward Attendant, Medical Officer, Hospital Attendant',
     'As per post: 8th/10th for attendant, ANM/GNM/B.Sc Nursing, DMLT, D.Pharm, MBBS',
     'Written exam, skill test or interview and document verification'),
    ('upsc-jobs', 'UPSC Jobs', '🏛️', r'\bUPSC\b|union public service',
     'Union Public Service Commission (UPSC)',
     'Civil Services (IAS, IPS, IFS), NDA, CDS, CAPF AC, ESE, CMS and direct recruitment posts',
     'Graduation for most exams; 12th for NDA; professional degree for ESE and CMS',
     'Prelims, mains and interview (civil services) or written exam / recruitment test plus interview'),
    ('technical-jobs', 'Technical Jobs', '🛠️', r'\btechnician\b|\btechnical\b|\bengineer\b|\bJE\b|junior engineer|\bITI\b|\bdiploma\b|\belectrician\b|\bfitter\b|\bmechanic\b|\bwelder\b',
     'PSUs, railways, state power and water departments, DRDO, ISRO and municipal bodies',
     'Junior Engineer, Technician, Electrician, Fitter, Mechanic, Assistant Engineer',
     'ITI, diploma or B.Tech in the related trade',
     'Written / computer test, trade test or skill test and document verification'),
    ('hkrn-jobs', 'HKRN Jobs', '🧾', r'\bHKRN\b|haryana kaushal rozgar',
     'Haryana Kaushal Rozgar Nigam (HKRN) for Haryana government departments',
     'Clerk, Data Entry Operator, Driver, Helper, Peon, Teacher, Nurse and other contract posts',
     'Haryana resident; education as per the post; registration on the HKRN portal (with Parivar Pehchan Patra)',
     'Points based merit from the HKRN portal (income, age, experience, socio-economic criteria)'),
    ('peon-jobs', 'Peon Jobs', '📦', r'\bpeon\b|\bchaprasi\b|multi[- ]?tasking|\bMTS\b|\bgroup ?d\b|\bchowkidar\b|\boffice (?:attendant|boy)\b',
     'Courts, district offices, SSC (MTS), banks, universities and state departments',
     'Peon, MTS, Group D, Office Attendant, Chowkidar, Daftari',
     'Usually 8th or 10th pass',
     'Written exam or interview / merit list, depending on the office'),
    ('clerk-jobs', 'Clerk Jobs', '🗃️', r'\bclerks?\b|\bLDC\b|\bUDC\b|\bLDA\b|junior assistant|\btypist\b|lower division|upper division',
     'SSC (CHSL), banks (IBPS/SBI clerk), courts, state service boards and universities',
     'LDC, UDC, Junior Assistant, Clerk-cum-Typist, Office Assistant',
     '12th or graduation; typing speed is often required',
     'Written / computer exam and typing or skill test'),
    ('driver-jobs', 'Driver Jobs', '🚗', r'\bdrivers?\b|\bchalak\b',
     'Courts, state transport, police, district offices, banks and central departments',
     'Driver, Staff Car Driver, Driver Constable, Heavy Vehicle Driver',
     '8th or 10th pass with a valid driving licence (LMV/HMV) and driving experience',
     'Driving test, trade test and document verification'),
    ('forest-jobs', 'Forest Jobs', '🌳', r'\bforests?\b|\bforester\b|van rakshak|van vibhag|\bwildlife\b|\bvanrakshak\b',
     'State forest departments, state service boards and wildlife institutes',
     'Forest Guard, Forester, Range Officer, Van Rakshak, Wildlife posts',
     '12th for forest guard, graduation (often science) for forester and range officer',
     'Written exam, physical test (walking / running) and medical'),
    ('stenographer-jobs', 'Stenographer Jobs', '⌨️', r'\bsteno',
     'SSC, courts, state service commissions and central departments',
     'Stenographer Grade C and D, Personal Assistant, Steno-typist',
     '12th pass with shorthand speed as given in the notification',
     'Written exam and shorthand skill test'),
    ('metro-railway-jobs', 'Metro Railway Jobs', '🚇', r'\bmetro\b|\bDMRC\b|\bMMRCL?\b|\bBMRCL\b|\bNMRC\b|\bLMRC\b|\bUPMRC\b|\bKMRL\b|\bGMRC\b|\bCMRL\b',
     'Delhi Metro, Mumbai Metro, Bangalore Metro, UP Metro, Kochi Metro and other metro rail corporations',
     'Station Controller, Train Operator, Junior Engineer, Maintainer, Customer Relation Assistant',
     'Diploma or B.Tech for technical posts, ITI for maintainer, graduation for CRA',
     'Computer based test, psycho test for train operator, medical and document check'),
    ('post-office-jobs', 'Post Office Jobs', '📮', r'post office|\bpostal\b|india post|\bGDS\b|gramin dak|dak sevak|\bpostman\b|mail guard',
     'India Post (Department of Posts) and postal circles',
     'Gramin Dak Sevak (BPM, ABPM), Postman, Mail Guard, MTS, Postal Assistant, Staff Car Driver',
     '10th pass for GDS (with local language); 12th or graduation for other posts',
     'Merit list from 10th marks for GDS; exam for postman and other posts'),
    ('airports-jobs', 'Airports Jobs', '🛫', r'\bairports?\b|\bAAI\b|airports authority|\baviation\b',
     'Airports Authority of India (AAI), AI Airport Services and aviation bodies',
     'Junior Executive (ATC, Engineering), Senior Assistant, Fire Service, Customer Agent, Handyman',
     '10th/12th for handyman and agents, diploma for senior assistant, B.Tech or graduation for executive posts',
     'Computer based test, document check, physical or voice test for some posts'),
    ('court-jobs', 'Court Jobs', '⚖️', r'\bcourts?\b|\bjudicial\b|\bjudiciary\b|\btribunal\b',
     'Supreme Court, High Courts, district courts and tribunals',
     'Clerk, Stenographer, Peon, Process Server, Driver, Civil Judge, Court Manager',
     '8th / 10th for peon, 12th or graduation for clerk and steno, LLB for judicial posts',
     'Written exam, typing / steno test, interview for some posts'),
    ('district-court-jobs', 'District Court Jobs', '🏢', r'district (?:court|judge|(?:and|&) sessions)|civil court|sessions court|district judiciary',
     'District and Sessions Courts across states',
     'Clerk, Stenographer, Peon, Process Server, Driver, Chowkidar',
     '8th or 10th for peon, 12th or graduation for clerk, shorthand for steno',
     'Written exam, skill test and interview'),
    ('high-court-jobs', 'High Court Jobs', '🏛', r'high court',
     'High Courts of all states',
     'Assistant, Clerk, Stenographer, Personal Assistant, Driver, Peon, Civil Judge',
     '10th to graduation depending on the post; LLB for judicial service',
     'Written exam, typing / steno skill test and interview'),
    ('computer-science-jobs', 'Computer Science Jobs', '💻', r'computer science|\bMCA\b|\bBCA\b|\bprogrammer\b|software (?:developer|engineer)|\bB\.?Tech.{0,20}\b(?:CS|CSE)\b',
     'NIC, C-DAC, banks (IT officer), PSUs, universities and state IT departments',
     'Programmer, Scientist-B (CS), IT Officer, Software Developer, System Analyst',
     'B.Tech/BE (CS/IT), MCA, BCA or M.Sc (CS) as given in the notification',
     'Written / computer test, interview, or GATE score for some posts'),
    ('it-jobs', 'IT Jobs', '🖥️', r'\bIT\b|(?i:information technology|computer operator|system analyst|\bnetwork\b|\bcyber\b|data scientist|\bprogrammer\b|\bdeveloper\b)',
     'NIC, banks, PSUs, e-governance societies, state IT departments and institutes',
     'IT Officer, Computer Operator, Network Engineer, System Analyst, Cyber Security posts',
     'Diploma / B.Tech in CS or IT, BCA, MCA or certificate in computers depending on post',
     'Written / skill test and interview'),
    ('agriculture-jobs', 'Agriculture Jobs', '🌾', r'agricultur|\bkrishi\b|horticultur|veterinar|animal husbandry|\bfisheries\b|\bICAR\b|\bKVK\b|\bdairy\b|agronom',
     'State agriculture departments, ICAR institutes, KVKs, agricultural universities and cooperative bodies',
     'Agriculture Officer, Field Officer, Technical Assistant, Veterinary Officer, Research Associate',
     'B.Sc / M.Sc Agriculture, B.V.Sc, diploma in agriculture or as per post',
     'Written exam and / or interview'),
    ('apprenticeship', 'Apprenticeship', '🧰', r'\bapprentices?(?:hip)?\b',
     'Railways (RRC), PSUs (ONGC, IOCL, NTPC, BHEL), banks, DRDO and state transport',
     'Trade Apprentice, Graduate Apprentice, Technician (Diploma) Apprentice',
     '10th + ITI for trade apprentice; diploma or graduation for other categories',
     'Merit list from 10th / ITI / degree marks in most cases; no written exam for many'),
    ('university-jobs', 'University Jobs', '🎓', r'\buniversity\b|vishwavidyalaya|\bcollege\b|\bIIT\b|\bNIT\b|\bIIIT\b|\bIISER\b',
     'Central and state universities, IITs, NITs, IIITs and colleges',
     'Assistant Professor, Professor, Registrar, Lab Assistant, Clerk, Project Staff',
     'Master degree with NET / SET / Ph.D for faculty; 12th or graduation for non-teaching posts',
     'Interview for faculty; written / skill test for non-teaching posts'),
    ('psu-jobs', 'PSU Jobs', '🏭', r'\bONGC\b|\bNTPC\b|\bBHEL\b|\bSAIL\b|\bGAIL\b|\bIOCL\b|indian oil|\bHPCL\b|\bBPCL\b|coal india|\bNMDC\b|\bBEL\b|\bHAL\b|\bBEML\b|\bPGCIL\b|power grid|\bNHPC\b|\bSJVN\b|\bTHDC\b|\bNLC\b|\bRINL\b|\bNALCO\b|\bMOIL\b|hindustan copper|oil india|\bEIL\b|\bRITES\b|\bIRCON\b|\bRVNL\b|\bCONCOR\b|\bBSNL\b|\bNFL\b|\bRCF\b|\bECIL\b|\bIREL\b|\bBDL\b|mazagon|\bGRSE\b|cochin shipyard|\bNBCC\b|\bPSU\b',
     'Central PSUs such as ONGC, NTPC, BHEL, SAIL, GAIL, IOCL, Coal India, BEL, HAL and others',
     'Graduate Engineer Trainee, Management Trainee, Executive, Technician, Apprentice',
     'B.Tech / MBA / CA / graduation for executive posts; ITI or diploma for non-executive posts',
     'GATE score or written test, group discussion and interview'),
    ('pwd-jobs', 'PWD Jobs', '🏗️', r'\bPWD\b|public works|lok nirman|\bPHED\b',
     'State Public Works Departments (PWD), PHED and engineering services',
     'Junior Engineer, Assistant Engineer, Draughtsman, Work Inspector, Clerk',
     'Diploma or B.Tech in civil / electrical / mechanical; ITI for draughtsman',
     'Written exam through state service boards and document verification'),
    ('part-time-jobs', 'Part Time Jobs', '⏱️', r'part[- ]?time|guest (?:faculty|teacher|lecturer)',
     'Schools, colleges, universities and offices that hire part-time or guest staff',
     'Guest Faculty, Part Time Teacher, Part Time Doctor, Counsellor',
     'As given in each notification',
     'Interview or merit list'),
    ('startup-jobs', 'Startup Jobs', '🚀', r'\bstart-?ups?\b|\bincubat',
     'Government startup missions, incubation centres and startup schemes',
     'Startup Fellow, Incubation Manager, Programme Associate',
     'As given in each notification',
     'Interview or merit'),
    ('assistant-jobs', 'Assistant Jobs', '📋', r'\bassistants?\b',
     'Central ministries, state service boards, PSUs, banks, universities and research institutes',
     'Assistant, Junior Assistant, Office Assistant, Technical Assistant, Lab Assistant, Assistant Professor',
     'From 12th pass to post graduation depending on the post',
     'Written / computer exam, skill test or interview'),
    ('data-entry-operator-jobs', 'Data Entry Operator Jobs', '⌨', r'data entry|\bDEO\b',
     'District offices, health missions, courts, PSUs and outsourcing agencies of government departments',
     'Data Entry Operator, Computer Operator, Data Assistant',
     '12th or graduation with computer knowledge and typing speed',
     'Typing / skill test, written test or interview'),
    ('sea-jobs', 'Sea Samundar Jobs', '🌊', r'merchant navy|\bseam[ae]n\b|\bsailors?\b|\bshipping\b|\bshipyard\b|port (?:authority|trust)|\bmarine\b|\bdredging\b|\bdeck\b',
     'Port authorities, shipyards, Shipping Corporation, Dredging Corporation, Navy and Coast Guard',
     'Sailor, Navik, Deck Rating, Marine Engineer, Pilot, Port Assistant, Seaman',
     '10th / 12th for ratings and sailors; diploma or degree in marine engineering for technical posts',
     'Written exam, medical (sea fitness), interview'),
    ('work-from-home-jobs', 'Work From Home Jobs', '🏠', r'work from home|\bWFH\b|remote (?:work|job)',
     'Government projects or bodies that allow remote work (rare; listed only when officially mentioned)',
     'Consultant, Content Writer, Data / IT roles',
     'As given in each notification',
     'Interview or test as given in the notification'),
    ('aiims-jobs', 'AIIMS Hospital Jobs', '🩻', r'\bAIIMS\b',
     'All India Institutes of Medical Sciences (AIIMS) across India',
     'Nursing Officer, Senior Resident, Junior Resident, Faculty, Group B and C posts',
     'B.Sc Nursing / GNM for nursing officer, MBBS / MD for residents, other qualifications as per post',
     'NORCET / CRE computer test for nursing and Group B/C; interview for residents and faculty'),
    ('scientist-jobs', 'Scientist Jobs', '🧪', r'\bscientists?\b|research (?:associate|fellow|scientist)|\bJRF\b|\bSRF\b|\bISRO\b|\bDRDO\b|\bCSIR\b|\bICMR\b|\bBARC\b|\bICAR\b',
     'ISRO, DRDO, CSIR labs, ICMR, BARC, ICAR and research institutes',
     'Scientist / Engineer, Research Associate, JRF, SRF, Project Scientist',
     'M.Sc / B.Tech / M.Tech / Ph.D; GATE or NET for many posts',
     'Written test or GATE score, then interview'),
]

_COMPILED = [(c[0], re.compile(c[3], re.I if c[0] not in ('it-jobs',) else 0)) for c in CATEGORIES]
_BY_SLUG = {c[0]: c for c in CATEGORIES}
# Home "Sarkari Jobs by Category" bar: these keep their own photo icons
HOME_BAR = ('railway-jobs', 'bank-jobs', 'police-jobs', 'army-jobs', 'teaching-jobs', 'medical-jobs')


def job_text(job, safe, with_qual=False):
    """Title + organization + post name. Qualification text only when asked:
    it is full of generic words ('recognised university', 'medical fitness')
    that would put almost every job in the wrong category."""
    bd = job.get('basic_details') or {}
    parts = [bd.get('job_title') or job.get('title'), bd.get('organization_name') or job.get('organization'),
             bd.get('post_name') or job.get('post_name')]
    if with_qual:
        q = job.get('qualification') or {}
        parts.append(q.get('details') or q.get('education_qualification') if isinstance(q, dict) else q)
    return ' '.join(safe(p) for p in parts if p)

_QUAL_CATS = {'computer-science-jobs'}


def classify(jobs, safe):
    """{slug: [job, ...]} keeping the input order (newest first)."""
    out = {c[0]: [] for c in CATEGORIES}
    for j in jobs:
        t = job_text(j, safe)
        if not t:
            continue
        tq = None
        for slug, rx in _COMPILED:
            if slug in _QUAL_CATS:
                if tq is None: tq = job_text(j, safe, True)
                if rx.search(tq): out[slug].append(j)
            elif rx.search(t):
                out[slug].append(j)
    return out


def _seo_html(cat, n, year, e, others):
    slug, name, icon, _rx, who, posts, elig, sel = cat
    nm = f'{name} {year}'
    state = (f'<p>Abhi is page par <b>{n}</b> {e(name)} ki notification hai. Har card par last date / exam date aur posts ki ginti di gayi hai; poori jaankari ke liye card kholein.</p>'
             if n else
             f'<p><b>Abhi {e(name)} ki koi nayi notification open nahi hai.</b> Jaise hi koi naya {e(name)} form aata hai, woh apne aap yahan dikh jayega. Is page ko bookmark karein ya Job Alert chalu rakhein.</p>')
    faq = [
        (f'{name} {year} ki notification kahan dekhein?',
         f'Is page par sabhi open {name} ek jagah milti hain. Har job ke page par dates, fee, age limit, eligibility aur official links diye gaye hain.'),
        (f'{name} ke liye kaun apply kar sakta hai?', f'{elig}. Har notification ki apni shartein hoti hain, apply karne se pehle notification zaroor padhein.'),
        (f'{name} me selection kaise hota hai?', f'{sel}.'),
    ]
    faq_html = ''.join(f'<details class="cat-faq"><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in faq)
    ld = json.dumps({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]},
        ensure_ascii=False).replace('</', '<\\/')
    rel = ''.join(f'<a class="cat-rel" href="/category/{o[0]}/">{o[2]} {e(o[1])}</a>' for o in others)
    return (f'<section class="cat-seo" data-seo-hub="1">'
            f'<p class="cat-lead">{icon} <b>{e(nm)}</b>: {e(who)} ki taraf se aane wali sarkari naukri ki notification yahan ek jagah.</p>'
            f'{state}'
            f'<details class="cat-more"{"" if n else " open"}><summary>{e(name)} ke baare me: posts, eligibility, selection</summary>'
            f'<h2>{e(nm)}: kaun bharti karta hai</h2><p>{e(who)}.</p>'
            f'<h2>Aam posts</h2><p>{e(posts)}.</p>'
            f'<h2>Eligibility</h2><p>{e(elig)}.</p>'
            f'<h2>Selection process</h2><p>{e(sel)}.</p>'
            f'<h2>FAQ</h2>{faq_html}</details>'
            f'<div class="cat-rels">{rel}</div>'
            f'<script type="application/ld+json">{ld}</script></section>')


CAT_CSS = ('<style>.cat-seo{background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:10px 12px;margin:0 0 10px;font-size:.82rem;line-height:1.55;color:#334155}'
           '.cat-seo p{margin:0 0 6px}.cat-seo h2{font-size:.88rem;margin:10px 0 4px;color:#0f172a}'
           '.cat-more>summary,.cat-faq>summary{cursor:pointer;font-weight:700;color:#1d4ed8;margin:4px 0}'
           '.cat-faq{border-top:1px solid #f1f5f9;padding:4px 0}.cat-rels{display:flex;flex-wrap:wrap;gap:5px;margin-top:8px}'
           '.cat-rel{font-size:.72rem;padding:3px 8px;border:1px solid #e2e8f0;border-radius:14px;color:#1e40af;background:#f8fafc;text-decoration:none}'
           '.cat-hub{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px;margin:0 0 12px}'
           '.cat-tile{display:flex;flex-direction:column;align-items:center;gap:3px;background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:10px 6px;text-align:center;text-decoration:none;color:#0f172a}'
           '.cat-tile:hover{border-color:#1d4ed8;box-shadow:0 2px 8px rgba(29,78,216,.12)}.cat-tile i{font-style:normal;font-size:1.6rem;line-height:1}'
           '.cat-tile b{font-size:.8rem}.cat-tile small{font-size:.68rem;font-weight:700;color:#15803d;background:#f0fdf4;border-radius:10px;padding:1px 8px}'
           '.cat-tile small.z{color:#64748b;background:#f1f5f9}</style>')


def build_category_pages(jobs, safe, e, build_listing_page, write, root, base_url, year):
    """Writes /category/<slug>/ for every category and the /category/ hub.
    Returns {slug: count} (used by the homepage category bar)."""
    groups = classify(jobs, safe)
    counts = {s: len(v) for s, v in groups.items()}
    for i, cat in enumerate(CATEGORIES):
        slug, name = cat[0], cat[1]
        others = [CATEGORIES[(i + k) % len(CATEGORIES)] for k in range(1, 7)]
        top = CAT_CSS + _seo_html(cat, counts[slug], year, e, others)
        desc = (f'{name} {year}: latest {name} notifications, last date, posts, eligibility and selection process. '
                f'{cat[4]}.')[:300]
        html = build_listing_page(f'{name} {year}', groups[slug], f'{base_url}/category/{slug}/',
                                  [('Sarkari Jobs by Category', f'{base_url}/category/')],
                                  desc=desc, top_html=top, list_noun='Jobs')
        write(str(root / 'category' / slug / 'index.html'), html)
    order = sorted(CATEGORIES, key=lambda c: -counts[c[0]])
    tiles = ''.join(
        f'<a class="cat-tile" href="/category/{c[0]}/"><i>{c[2]}</i><b>{e(c[1])}</b>'
        f'<small class="{"" if counts[c[0]] else "z"}">{counts[c[0]] if counts[c[0]] else "Coming soon"}{" Jobs" if counts[c[0]] else ""}</small></a>'
        for c in order)
    hub_top = (CAT_CSS + f'<section class="cat-seo" data-seo-hub="1"><p class="cat-lead"><b>Sarkari Jobs by Category {year}</b>: '
               f'har sarkari naukri ko uski category (SSC, Railway, Defence, Bank, Teaching, Medical, Court aur aur bhi) ke hisaab se chhanta gaya hai. '
               f'Category par click karke us tarah ki sabhi open jobs ek saath dekhein.</p></section>'
               f'<div class="cat-hub">{tiles}</div>')
    html = build_listing_page(f'Sarkari Jobs by Category {year}', [], f'{base_url}/category/', [],
                              desc=f'Sarkari Jobs by Category {year}: SSC, Railway, Bank, Police, Defence, Teaching, Medical, Court, PSU and {len(CATEGORIES)} job categories with live job counts.',
                              top_html=hub_top, list_noun='Categories', render_cards=False)
    write(str(root / 'category' / 'index.html'), html)
    return counts
