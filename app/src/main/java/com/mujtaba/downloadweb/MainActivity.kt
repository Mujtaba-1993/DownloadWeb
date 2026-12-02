package com.mujtaba.downloadweb

import android.content.Intent
import androidx.appcompat.app.AppCompatActivity
import android.os.Bundle
import com.mujtaba.downloadweb.editor.EditorActivity
import kotlinx.android.synthetic.main.activity_main.*

class MainActivity : AppCompatActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)

        // Use the WebView from the layout so the buttons below it stay visible.
        webView.settings.javaScriptEnabled = true
        webView.loadUrl("https://en.savefrom.net/18/")

        youtubeBtn.setOnClickListener {
            val intentYoutube = Intent(this, YoutubeActivity::class.java)
            startActivity(intentYoutube)
        }

        editorBtn.setOnClickListener {
            startActivity(Intent(this, EditorActivity::class.java))
        }
    }
}
