import streamlit as st
import pandas as pd
import time
from backend import send_email_with_csv, trigger_sasha_call, client, send_email
from model import get_status


# --- STREAMLIT UI ---
st.set_page_config(page_title="Sasha Call Control", page_icon="📞", layout="wide")
st.title("📞 Sasha Call Dashboard")

# 1. Selection Mode
mode = st.radio("Select Calling Mode:", ["Individual Calling", "Batch Calling"], horizontal=True)

st.divider()

# --- INDIVIDUAL CALLING MODE ---
if mode == "Individual Calling":
    st.subheader("Single Customer Outreach")
    
    col1,col2, col3 = st.columns(3)
    # phone, customer_name, item_name, cost_price, address, reason
    with col1:
        customer_name = st.text_input("Customer Name", placeholder="e.g. Ayush")
        phone = st.text_input("Phone Number", placeholder="+91XXXXXXXXXX")
    with col2:
        item_name = st.text_input("Item Name", placeholder="e.g. Leather Jacket")
        reason = st.selectbox("Reason for Call", ["cod_verification", "address_missing", "payment_failure", "delayed_shipping", "abandoned_cart"])
    with col3:
        cost_price = st.text_input("Cost Price", placeholder="e.g. 1999")
        address = st.text_input("Address", placeholder="e.g. 123, Main Street")

    if st.button("🚀 Call Now", type="primary", use_container_width=True):
        if phone and customer_name:
            with st.spinner(f"Connecting Sasha to {customer_name}..."):
                 # Simulate call setup time
                # 1. Trigger the call
                
                res = trigger_sasha_call(phone, customer_name, item_name, cost_price, address, reason)
                time.sleep(5)
                if not res or "Error" in str(res):
                    st.error(res if res else "Call failed to initiate.")
                    
                    # 2. Start monitoring for the call to end
            new_mess = "Conversation in progress..."
            counter = 0
            
            try: 
                while True:
                    with st.spinner(new_mess):
                    # Fetch the latest status from ElevenLabs
                        conv_details = client.conversational_ai.conversations.get(conversation_id=res)
                        current_state = conv_details.status # 'in-progress', 'processing', 'done'
                        
                        if current_state in ["done"]:
                            break
                        if current_state == "initiated":
                            new_mess = f"Call is rinnging..."
                            counter += 7
                        if current_state == "in-progress":
                            new_mess = f"{customer_name} has attended the call..."
                        if counter > 45:
                            break

                        time.sleep(3) # Check every 10 seconds

            except Exception as e:
                st.write("Error while monitoring call: ", e)

            mess = f"Call with {customer_name} finished. Fetching summary..." if current_state == "done" else f"{customer_name} could not attend the call."

            with st.spinner(mess):
                time.sleep(3)
            
            # 3. Extract and display the final details
            # ElevenLabs 2026 Path: analysis -> summary
                analysis = conv_details.analysis
                summary_ = analysis.transcript_summary  if analysis and analysis.transcript_summary  else "Customer probably didn't attend the call"

                whole_conv = ""
                for i in conv_details.transcript:
                    whole_conv += f"{i.role} : {i.message}"
                whole_conv = "No Conversations" if not whole_conv else whole_conv
                
                if mess == f"{customer_name} could not attend the call.":
                    whole_conv = f"{customer_name} could not attend the call."
                elif summary_ == "Customer probably didn't attend the call":
                    whole_conv = f"{customer_name} is unreachable. No conversations happened."
 
                try:
                    status_ = get_status(reason, whole_conv).status
                except:
                    status_ = "failed_to_determine"

                # Store in your CSV or Session State for the combined report
                new_data = {
                    "Name": customer_name,
                    "ID": res,
                    "Summary": summary_,
                    "Status": status_
                }

                subject = f"""This is the summary of the call with {new_data['Name']} with Sasha\nStatus: {new_data['Status']}\nSummary: {new_data['Summary']}
                            """
                
                send_email("ayushkumarrio22@gmail.com", f"Call Summary - {customer_name.title()}", subject)

                st.write("Call summary is emailed to your number")

        else:
            st.warning("Please fill all fields.")

else:
    st.subheader("Batch Outreach via CSV")
    st.info("Upload a CSV with columns: **phone**, **name**, **item**, **status**")
    
    uploaded_file = st.file_uploader("Upload Customer CSV", type=["csv"])
    
    if uploaded_file:
        try:
            df = pd.read_csv(uploaded_file)
            st.dataframe(df, use_container_width=True)

        except:
            st.warning("Wrong format in CSV. Please ensure all required columns are present.")

        

        if st.button("Call Everyone", type="primary", use_container_width=True):
            all_results = []
            
            for index, row in df.iterrows():
                
                if row['phone'] and row['customer_name']:
                    customer_name = row['customer_name']
                    phone = row['phone']
                    item_name = row['item_name']
                    cost_price = row['cost_price']
                    address = row['address']
                    reason = row['reason']
                    with st.spinner(f"Connecting Sasha to {customer_name}..."):
                        # 1. Trigger the call

                        res = trigger_sasha_call("+" + str(phone), customer_name, item_name, cost_price, address, reason)
                        
                        time.sleep(5)
                        if not res or "Error" in str(res):
                            st.error(res if res else "Call failed to initiate.")
                            
                        # 2. Start monitoring for the call to end
                    new_mess = "Conversation in progress..."
                    counter = 0
                    try: 
                        while True:
                            with st.spinner(new_mess):
                            # Fetch the latest status from ElevenLabs
                                conv_details = client.conversational_ai.conversations.get(conversation_id=res)
                                current_state = conv_details.status # 'in-progress', 'processing', 'done'
                                
                                if current_state in ["done"]:
                                    break
                                if current_state == "initiated":
                                    new_mess = f"Call is rinnging..."
                                    counter += 5
                                if current_state == "in-progress":
                                    new_mess = f"{customer_name} has attended the call..."
                                if counter > 45:
                                    break

                            time.sleep(3) # Check every 10 seconds

                    except Exception as e:
                        st.write("Error while monitoring call: ", e)
                        
                    mess = f"Call with {customer_name} finished. Fetching summary..." if current_state == "done" else f"{customer_name} could not attend the call."
                    with st.spinner(mess):
                        time.sleep(5) # Small delay to ensure analysis is ready
                        # 3. Extract and display the final details
                        analysis = conv_details.analysis
                        summary_ = analysis.transcript_summary if analysis and analysis.transcript_summary else "Customer probably didn't attend the call"

                        whole_conv = ""
                        for i in conv_details.transcript:
                            whole_conv += f"{i.role} : {i.message}"
                        whole_conv = "No Conversations" if not whole_conv else whole_conv

                        if mess == f"{customer_name} could not attend the call.":
                            whole_conv = f"{customer_name} could not attend the call."
                        elif summary_ == "Customer probably didn't attend the call":
                            whole_conv = f"{customer_name} is unreachable. No conversations happened."
                        try:
                            status_ = get_status(reason, whole_conv).status
                        except:
                            status_ = "failed_to_determine"

                        
                        
                        # Store in your CSV or Session State for the combined report
                        new_data = [customer_name, res, reason, summary_, status_]

                        all_results.append(new_data)
            with st.spinner("Generating final report..."):

                df = pd.DataFrame(all_results, columns=["Name", "ID", "Reason", "Summary", "Status"])
                
                
                send_email_with_csv(
                    to_email="ayushkumarrio22@gmail.com",   #Owner Email
                    subject="Batch Call Summary",
                    body="Hi,\nThis is the summary of batch calls with Sasha\nHere's the full report:",
                    df=df,
                    filename="batch_call_summary.csv"
                )
                time.sleep(2)
            st.write("Summary report has been emailed to you!!")


        








# --- BATCH CALLING MODE ---
# else:
#     st.subheader("Batch Outreach via CSV")
#     st.info("Upload a CSV with columns: **phone**, **name**, **item**, **status**")
    
#     uploaded_file = st.file_uploader("Upload Customer CSV", type=["csv"])
    
#     if uploaded_file:
#         df = pd.read_csv(uploaded_file)
#         st.dataframe(df, use_container_width=True)
        
#         if st.button("🔥 Call Everyone", type="primary"):
#             progress_bar = st.progress(0)
#             status_text = st.empty()
            
#             for index, row in df.iterrows():
#                 # Update UI
#                 status_text.text(f"Calling {row['name']} ({index+1}/{len(df)})...")
                
#                 # Trigger Call
#                 # trigger_sasha_call(str(row['phone']), row['name'], row['item'], row['status'])
#                 res = None
                
#                 # Update progress
#                 progress_bar.progress((index + 1) / len(df))
#                 time.sleep(1) # Small delay to avoid API rate limits
                
#             st.success("✅ Batch Calling Completed!")