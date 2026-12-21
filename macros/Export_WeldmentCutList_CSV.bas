Attribute VB_Name = "Export_WeldmentCutList_CSV"
Option Explicit

Private Function Quoted(ByVal value As String) As String
    Quoted = """" & Replace(value, """", """""") & """"
End Function

Private Function Prop(ByVal mgr As SldWorks.CustomPropertyManager, ByVal key As String) As String
    Dim raw As String, resolved As String
    Call mgr.Get4(key, False, raw, resolved)
    If Len(resolved) = 0 Then resolved = raw
    Prop = Trim$(resolved)
End Function

Private Function NumericProp(ByVal mgr As SldWorks.CustomPropertyManager, ByVal key As String) As String
    Dim value As String
    value = LCase$(Prop(mgr, key))
    Select Case key
        Case "LENGTH": value = Replace(value, "mm", "")
        Case "MASS": value = Replace(value, "kg", "")
        Case "ANGLE1", "ANGLE2": value = Replace(Replace(value, ChrW(176), ""), "deg", "")
    End Select
    NumericProp = Quoted(Replace(Trim$(value), ",", "."))
End Function

Private Sub Visit(ByVal feature As SldWorks.Feature, ByVal stream As Object, ByVal seen As Object)
    Dim child As SldWorks.Feature, mgr As SldWorks.CustomPropertyManager
    Dim folder As SldWorks.BodyFolder, record As String
    If feature.GetTypeName2 = "CutListFolder" Then
        If seen.Exists(feature.Name) Then Exit Sub
        Set folder = feature.GetSpecificFeature2
        If folder.GetBodyCount = 0 Then Exit Sub
        seen.Add feature.Name, True
        Set mgr = feature.CustomPropertyManager
        record = CStr(seen.Count) & "," & Quoted(feature.Name) & "," & _
            Quoted(Prop(mgr, "DESCRIPTION")) & "," & Quoted(Prop(mgr, "MATERIAL")) & "," & _
            NumericProp(mgr, "LENGTH") & "," & NumericProp(mgr, "QUANTITY") & "," & _
            NumericProp(mgr, "MASS") & "," & NumericProp(mgr, "ANGLE1") & "," & NumericProp(mgr, "ANGLE2")
        stream.WriteText record & vbCrLf
    End If
    Set child = feature.GetFirstSubFeature
    Do Until child Is Nothing
        Visit child, stream, seen
        Set child = child.GetNextSubFeature
    Loop
End Sub

Public Sub main()
    Dim app As SldWorks.SldWorks, doc As SldWorks.ModelDoc2
    Dim feature As SldWorks.Feature, stream As Object, seen As Object
    Dim target As String
    Set app = Application.SldWorks
    Set doc = app.ActiveDoc
    If doc Is Nothing Then Exit Sub
    If doc.GetType <> swDocPART Or doc.GetPathName = "" Then
        MsgBox "Open a saved weldment part first."
        Exit Sub
    End If
    target = doc.GetPathName & ".cutlist.csv"
    If Len(Dir$(target)) > 0 Then
        If MsgBox("Replace " & target & "?", vbYesNo) <> vbYes Then Exit Sub
    End If
    Set seen = CreateObject("Scripting.Dictionary")
    Set stream = CreateObject("ADODB.Stream")
    stream.Type = 2
    stream.Open
    stream.Charset = "utf-8"
    stream.WriteText "ItemNo,PartNo,Profile,Material,Length_mm,Qty,UnitMass_kg,Angle1_deg,Angle2_deg" & vbCrLf
    Set feature = doc.FirstFeature
    Do Until feature Is Nothing
        Visit feature, stream, seen
        Set feature = feature.GetNextFeature
    Loop
    stream.SaveToFile target, 2
    stream.Close
    MsgBox CStr(seen.Count) & " rows exported to " & target
End Sub
