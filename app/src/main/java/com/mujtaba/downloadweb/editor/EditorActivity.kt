package com.mujtaba.downloadweb.editor

import android.app.Activity
import android.content.ContentValues
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Color
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.provider.MediaStore
import android.view.ViewGroup
import android.widget.Button
import android.widget.EditText
import android.widget.HorizontalScrollView
import android.widget.LinearLayout
import android.widget.Toast
import androidx.appcompat.app.AlertDialog
import androidx.appcompat.app.AppCompatActivity
import java.io.File
import java.io.FileOutputStream

/** Free, dependency-free Canva-style design editor screen. */
class EditorActivity : AppCompatActivity() {

    private lateinit var editor: DesignEditorView
    private val palette = intArrayOf(
        Color.BLACK, Color.parseColor("#7D2AE8"), Color.parseColor("#00C4CC"),
        Color.parseColor("#FF5757"), Color.parseColor("#FFDE59"), Color.WHITE
    )
    private var paletteIndex = 0

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        title = "Design editor"

        editor = DesignEditorView(this)

        val toolbar = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        fun button(label: String, action: () -> Unit) {
            toolbar.addView(Button(this).apply {
                text = label
                isAllCaps = false
                setOnClickListener { action() }
            })
        }
        button("+ Text") { askText("") { editor.add(DesignEditorView.TextElement(it)) } }
        button("+ Box") { editor.add(DesignEditorView.ShapeElement(circle = false).apply { color = palette[1] }) }
        button("+ Circle") { editor.add(DesignEditorView.ShapeElement(circle = true).apply { color = palette[2] }) }
        button("+ Image") { pickImage() }
        button("Color") {
            paletteIndex = (paletteIndex + 1) % palette.size
            editor.setSelectedColor(palette[paletteIndex])
        }
        button("Edit text") {
            val t = editor.selected as? DesignEditorView.TextElement
            if (t == null) toast("Select a text first") else askText(t.text) { editor.setSelectedText(it) }
        }
        button("Front") { editor.bringSelectedToFront() }
        button("Copy") { editor.duplicateSelected() }
        button("Delete") { editor.deleteSelected() }
        button("Undo") { editor.undo() }
        button("Save PNG") { savePng(editor.export()) }

        val scroller = HorizontalScrollView(this).apply { addView(toolbar) }
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            addView(scroller, LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))
            addView(editor, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f))
        }
        setContentView(root)
    }

    private fun askText(initial: String, onDone: (String) -> Unit) {
        val input = EditText(this).apply { setText(initial) }
        AlertDialog.Builder(this)
            .setTitle("Text")
            .setView(input)
            .setPositiveButton("OK") { _, _ ->
                val value = input.text.toString().trim()
                if (value.isNotEmpty()) onDone(value)
            }
            .setNegativeButton("Cancel", null)
            .show()
    }

    private fun pickImage() {
        val intent = Intent(Intent.ACTION_GET_CONTENT).apply { type = "image/*" }
        startActivityForResult(Intent.createChooser(intent, "Pick image"), REQUEST_IMAGE)
    }

    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == REQUEST_IMAGE && resultCode == Activity.RESULT_OK) {
            val uri = data?.data ?: return
            val bmp = decodeSampled(uri, 1024)
            if (bmp == null) toast("Could not open image")
            else editor.add(DesignEditorView.ImageElement(bmp).apply {
                scale = (editor.width * 0.6f / bmp.width).coerceAtMost(1f)
            })
        }
    }

    /** Decodes an image no larger than [maxSide] pixels to avoid running out of memory. */
    private fun decodeSampled(uri: Uri, maxSide: Int): Bitmap? = try {
        val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        contentResolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it, null, bounds) }
        var sample = 1
        while (bounds.outWidth / sample > maxSide || bounds.outHeight / sample > maxSide) sample *= 2
        val opts = BitmapFactory.Options().apply { inSampleSize = sample }
        contentResolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it, null, opts) }
    } catch (e: Exception) {
        null
    }

    private fun savePng(bitmap: Bitmap) {
        val name = "design_${System.currentTimeMillis()}.png"
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                val values = ContentValues().apply {
                    put(MediaStore.MediaColumns.DISPLAY_NAME, name)
                    put(MediaStore.MediaColumns.MIME_TYPE, "image/png")
                    put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_PICTURES + "/DownloadWeb")
                }
                val uri = contentResolver.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values)
                    ?: throw IllegalStateException("No MediaStore URI")
                contentResolver.openOutputStream(uri)?.use { bitmap.compress(Bitmap.CompressFormat.PNG, 100, it) }
                toast("Saved to Pictures/DownloadWeb")
            } else {
                // App-specific folder: needs no storage permission.
                val dir = getExternalFilesDir(Environment.DIRECTORY_PICTURES) ?: filesDir
                val file = File(dir, name)
                FileOutputStream(file).use { bitmap.compress(Bitmap.CompressFormat.PNG, 100, it) }
                toast("Saved to ${file.absolutePath}")
            }
        } catch (e: Exception) {
            toast("Save failed: ${e.message}")
        }
    }

    private fun toast(msg: String) = Toast.makeText(this, msg, Toast.LENGTH_SHORT).show()

    companion object {
        private const val REQUEST_IMAGE = 41
    }
}
