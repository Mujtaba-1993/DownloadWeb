package com.mujtaba.downloadweb.editor

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.DashPathEffect
import android.graphics.Paint
import android.graphics.RectF
import android.util.AttributeSet
import android.view.MotionEvent
import android.view.View
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.sin

/**
 * A small Canva-style design surface built on Android's Canvas.
 *
 * Each element has a centre (x, y), a scale and a rotation, like Canva's JSON elements.
 * One finger drags the selected element. Two fingers scale and rotate it.
 */
class DesignEditorView @JvmOverloads constructor(
    context: Context,
    attrs: AttributeSet? = null
) : View(context, attrs) {

    abstract class Element {
        var x = 0f
        var y = 0f
        var scale = 1f
        var rotation = 0f // degrees
        var color = Color.BLACK

        abstract val baseWidth: Float
        abstract val baseHeight: Float

        /** Draws the element centred on (0, 0) in its own unscaled space. */
        abstract fun drawLocal(canvas: Canvas)
        abstract fun copy(): Element

        protected fun <T : Element> copyBase(target: T): T {
            target.x = x; target.y = y; target.scale = scale
            target.rotation = rotation; target.color = color
            return target
        }

        fun draw(canvas: Canvas) {
            canvas.save()
            canvas.translate(x, y)
            canvas.rotate(rotation)
            canvas.scale(scale, scale)
            drawLocal(canvas)
            canvas.restore()
        }

        /** True when the screen point (px, py) falls inside this element. */
        fun contains(px: Float, py: Float): Boolean {
            val rad = Math.toRadians(-rotation.toDouble())
            val dx = px - x
            val dy = py - y
            val lx = (dx * cos(rad) - dy * sin(rad)).toFloat() / scale
            val ly = (dx * sin(rad) + dy * cos(rad)).toFloat() / scale
            return lx >= -baseWidth / 2 && lx <= baseWidth / 2 &&
                ly >= -baseHeight / 2 && ly <= baseHeight / 2
        }
    }

    class TextElement(var text: String) : Element() {
        private val paint = Paint(Paint.ANTI_ALIAS_FLAG).apply { textSize = 64f }
        override val baseWidth: Float get() = max(paint.measureText(text), 20f)
        override val baseHeight: Float get() = paint.fontSpacing
        override fun drawLocal(canvas: Canvas) {
            paint.color = color
            val fm = paint.fontMetrics
            canvas.drawText(text, -baseWidth / 2, -(fm.ascent + fm.descent) / 2, paint)
        }
        override fun copy(): Element = copyBase(TextElement(text))
    }

    class ShapeElement(val circle: Boolean) : Element() {
        private val paint = Paint(Paint.ANTI_ALIAS_FLAG)
        override val baseWidth = 240f
        override val baseHeight = 240f
        override fun drawLocal(canvas: Canvas) {
            paint.color = color
            val r = RectF(-baseWidth / 2, -baseHeight / 2, baseWidth / 2, baseHeight / 2)
            if (circle) canvas.drawOval(r, paint) else canvas.drawRoundRect(r, 24f, 24f, paint)
        }
        override fun copy(): Element = copyBase(ShapeElement(circle))
    }

    class ImageElement(val bitmap: Bitmap) : Element() {
        private val paint = Paint(Paint.FILTER_BITMAP_FLAG)
        override val baseWidth: Float get() = bitmap.width.toFloat()
        override val baseHeight: Float get() = bitmap.height.toFloat()
        override fun drawLocal(canvas: Canvas) {
            canvas.drawBitmap(bitmap, -baseWidth / 2, -baseHeight / 2, paint)
        }
        override fun copy(): Element = copyBase(ImageElement(bitmap))
    }

    private val elements = mutableListOf<Element>()
    private val history = mutableListOf<List<Element>>()
    var selected: Element? = null
        private set

    var onSelectionChanged: ((Element?) -> Unit)? = null

    private val selectionPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        strokeWidth = 4f
        color = Color.parseColor("#7D2AE8")
        pathEffect = DashPathEffect(floatArrayOf(16f, 10f), 0f)
    }

    // Gesture state
    private var lastX = 0f
    private var lastY = 0f
    private var startDist = 0f
    private var startAngle = 0f
    private var startScale = 1f
    private var startRotation = 0f
    private var moved = false

    init {
        setBackgroundColor(Color.WHITE)
    }

    // ---------- Public editing API ----------

    fun add(element: Element) {
        saveHistory()
        if (element.x == 0f && element.y == 0f) {
            element.x = width / 2f
            element.y = height / 2f
        }
        elements.add(element)
        select(element)
    }

    fun deleteSelected() {
        val s = selected ?: return
        saveHistory()
        elements.remove(s)
        select(null)
    }

    fun bringSelectedToFront() {
        val s = selected ?: return
        saveHistory()
        elements.remove(s)
        elements.add(s)
        invalidate()
    }

    fun duplicateSelected() {
        val s = selected ?: return
        val c = s.copy()
        c.x += 40f; c.y += 40f
        add(c)
    }

    fun setSelectedColor(color: Int) {
        val s = selected ?: return
        saveHistory()
        s.color = color
        invalidate()
    }

    fun setSelectedText(text: String) {
        val s = selected as? TextElement ?: return
        saveHistory()
        s.text = text
        invalidate()
    }

    fun undo() {
        if (history.isEmpty()) return
        elements.clear()
        elements.addAll(history.removeAt(history.size - 1))
        select(null)
    }

    /** Renders the design without the selection outline. */
    fun export(): Bitmap {
        val bmp = Bitmap.createBitmap(max(width, 1), max(height, 1), Bitmap.Config.ARGB_8888)
        val c = Canvas(bmp)
        c.drawColor(Color.WHITE)
        elements.forEach { it.draw(c) }
        return bmp
    }

    // ---------- Internals ----------

    private fun saveHistory() {
        history.add(elements.map { it.copy() })
        if (history.size > 50) history.removeAt(0)
    }

    private fun select(e: Element?) {
        selected = e
        onSelectionChanged?.invoke(e)
        invalidate()
    }

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        elements.forEach { it.draw(canvas) }
        selected?.let { s ->
            canvas.save()
            canvas.translate(s.x, s.y)
            canvas.rotate(s.rotation)
            val hw = s.baseWidth * s.scale / 2 + 12f
            val hh = s.baseHeight * s.scale / 2 + 12f
            canvas.drawRect(-hw, -hh, hw, hh, selectionPaint)
            canvas.restore()
        }
    }

    override fun onTouchEvent(event: MotionEvent): Boolean {
        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                val hit = elements.lastOrNull { it.contains(event.x, event.y) }
                select(hit)
                lastX = event.x; lastY = event.y
                moved = false
            }
            MotionEvent.ACTION_POINTER_DOWN -> {
                val s = selected
                if (s != null && event.pointerCount >= 2) {
                    if (!moved) { saveHistory(); moved = true }
                    startDist = spacing(event)
                    startAngle = angle(event)
                    startScale = s.scale
                    startRotation = s.rotation
                }
            }
            MotionEvent.ACTION_MOVE -> {
                val s = selected ?: return true
                if (event.pointerCount >= 2) {
                    if (startDist > 0f) {
                        s.scale = (startScale * spacing(event) / startDist).coerceIn(0.1f, 10f)
                        s.rotation = startRotation + (angle(event) - startAngle)
                    }
                } else {
                    if (!moved) { saveHistory(); moved = true }
                    s.x += event.x - lastX
                    s.y += event.y - lastY
                    lastX = event.x; lastY = event.y
                }
                invalidate()
            }
            MotionEvent.ACTION_POINTER_UP -> {
                // Continue dragging with whichever finger stays down.
                val remaining = if (event.actionIndex == 0) 1 else 0
                lastX = event.getX(remaining); lastY = event.getY(remaining)
                startDist = 0f
            }
        }
        return true
    }

    private fun spacing(e: MotionEvent) = hypot(e.getX(0) - e.getX(1), e.getY(0) - e.getY(1))

    private fun angle(e: MotionEvent) =
        Math.toDegrees(atan2((e.getY(1) - e.getY(0)).toDouble(), (e.getX(1) - e.getX(0)).toDouble())).toFloat()
}
