package com.freeclip2hermes.bridge

import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.TextView
import androidx.recyclerview.widget.RecyclerView
import com.freeclip2hermes.bridge.model.HistoryItem
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

class HistoryAdapter : RecyclerView.Adapter<HistoryAdapter.ViewHolder>() {

    private var items: List<HistoryItem> = emptyList()

    fun submitList(list: List<HistoryItem>) {
        items = list
        notifyDataSetChanged()
    }

    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int): ViewHolder {
        val view = LayoutInflater.from(parent.context)
            .inflate(R.layout.item_history, parent, false)
        return ViewHolder(view)
    }

    override fun onBindViewHolder(holder: ViewHolder, position: Int) {
        holder.bind(items[position])
    }

    override fun getItemCount(): Int = items.size

    class ViewHolder(view: View) : RecyclerView.ViewHolder(view) {
        private val textQuery: TextView = view.findViewById(R.id.text_query)
        private val textReply: TextView = view.findViewById(R.id.text_reply)
        private val textTime: TextView = view.findViewById(R.id.text_time)

        fun bind(item: HistoryItem) {
            textQuery.text = item.text
            textReply.text = item.reply
            textTime.text = SimpleDateFormat("HH:mm", Locale.getDefault())
                .format(Date(item.timestamp))
        }
    }
}
